// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SnowTrailComponent.generated.h"

class UDecalComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UMaterialParameterCollection;
class UNiagaraSystem;
class UTextureRenderTarget2D;
class USkeletalMeshComponent;

/** One step lands: which foot (true = left), the walking speed (cm/s) and the surface (EYggStepSurface as uint8). Sent at
 *  the moment the crunch is heard (Chapter1_Camera_Spec.md 5.3: the step bob is locked to the footstep sound). */
DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnYggStep, bool /*bLeft*/, float /*SpeedCmS*/, uint8 /*Surface*/);

/** The Surface of FOnYggStep: which footstep sounds played (the same ground the prints and the sinking read). */
namespace EYggStepSurface
{
	enum Type : uint8
	{
		Snow = 0,
		Ice = 1,
		Rock = 2,      // moraine rubble and rock (the rig adds a rough micro-dip here)
		Ladder = 3,
	};
}

/**
 *  The owner's trail through the snow.
 *
 *  Deformation (default, ygg.Snow.Deform 0/1): a trail map follows the player (TrailAreaCm across). Every frame
 *  the feet paint into it wherever they are in snow, and the landscape material pushes its snow down by that map,
 *  so walking leaves a real trench (the same idea as Ghost of Yotei's displacement buffer). Old trail outside the
 *  area is forgotten.
 *  Also: each step kicks up a powder puff, the body sinks into deep snow, and deep snow is reported to survival.
 *  The older boot-print decals are still here behind ygg.Snow.Trails 0/1 (off by default).
 */
UCLASS(ClassGroup=(Survival), meta=(BlueprintSpawnableComponent))
class YGGDRASILSPEAK_API USnowTrailComponent : public UActorComponent
{
	GENERATED_BODY()

public:

	USnowTrailComponent();

	/** A foot-contact notify from the walk / run clips (UYggFootstepNotify), sent StepNotifyLead seconds BEFORE the
	 *  foot lands. While these arrive, they decide when a step sounds; the foot-height detection then only shapes the
	 *  prints. Only the player's body (Body) counts. */
	void OnFootContact(bool bLeft, USkeletalMeshComponent* Mesh);

	/** How long before the foot lands the notifies come (Tools/Anim/add_footstep_notifies.py places them so). The
	 *  snow steps the user approved started this early: their crunch builds up and peaks as the boot lands. */
	static constexpr float StepNotifyLead = 0.155f;

	/** Another person's boot (story NPCs walking with the player): presses a print into the same trail map as the
	 *  player's own, on the next few frames. FootLocation = the foot bone, Forward = where the person walks. Only the
	 *  mountain's snow takes it (one short trace); outside the trail map (TrailAreaCm round the player) it is dropped. */
	bool StampOtherFoot(const FVector& FootLocation, const FVector& Forward, bool bLeft, const AActor* Who);

	/** Every step of the owner, at the moment its sound is heard: a notify's step when its boot lands (the snow crunch
	 *  peaks there, the hard ground's clips hit there), the fallbacks (foot height, cadence net) at once. The view rig
	 *  is fed directly (UYggViewRigComponent::OnStep) unless it has bound itself here: one step, one bob either way. */
	FOnYggStep OnStep;

	/** Decal material for one boot print (decal colour: R = left foot, A = depth 0..1). */
	UPROPERTY(EditAnywhere, Category="Snow Trail")
	TObjectPtr<UMaterialInterface> FootprintMaterial;

	// ---- Deformation (trail map) ----

	/** Trail map (R: 0 untouched .. 1 fully pushed down) read by the landscape material. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UTextureRenderTarget2D> TrailMap;

	/** TrailArea = (centre X, centre Y, side length, on/off) for the landscape material. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UMaterialParameterCollection> TrailParameters;

	/** Soft round dab painted into the trail map where a lifted foot ploughs through deep snow (scalar parameter Depth). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UMaterialInterface> TrailBrush;

	/** Softened copy of TrailMap read by the landscape (R: print with rounded walls, G: wide spread for the snow banks). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UTextureRenderTarget2D> TrailSoftMap;

	/** Draws TrailSoftMap from TrailMap (texture parameter Trail, scalar Texel). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UMaterialInterface> TrailBlur;

	/** Boot-sole stamp painted into the trail map under a planted foot (scalar parameters Depth, Mirror = 1 for the left boot). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UMaterialInterface> BootBrush;

	/** Size of the boot print in the trail map (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="5"))
	float BootLengthCm = 31.f;

	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="3"))
	float BootWidthCm = 12.f;

	/** The sole's centre lies this far in front of the foot (ankle) bone (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	float SoleForwardCm = 6.f;

	/** Side length of the square the trail map covers, centred near the player (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="1000"))
	float TrailAreaCm = 5120.f;

	/** The map re-centres on the player when they get this far from its centre (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="100"))
	float RecentreDistanceCm = 1600.f;

	/** Radius of the channel a lifted foot ploughs through deep snow between prints (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="1"))
	float LegRadiusCm = 14.f;

	/** Old step puff (big translucent sprites: costly, read as paper). Off since 2026-11-13; ygg.Snow.Kick 2 brings it back to compare. */
	UPROPERTY(EditAnywhere, Category="Snow Trail")
	TObjectPtr<UNiagaraSystem> StepPuff;

	/** Each step on snow flicks a few solid clumps off the boot (SM_SnowClump, instanced, opaque): 3-12 by how soft. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Kick")
	TObjectPtr<UStaticMesh> ClumpMesh;

	UPROPERTY(EditAnywhere, Category="Snow Trail|Kick", meta=(ClampMin="0", ClampMax="256"))
	int32 MaxClumps = 72;

	/** Most prints alive at once; the oldest is reused. */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="1", ClampMax="2000"))
	int32 MaxPrints = 300;

	/** Seconds a print stays before it starts fading, and how long the fade takes. */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0"))
	float PrintLifeSeconds = 300.f;

	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0"))
	float PrintFadeSeconds = 30.f;

	/** Above this storm strength existing prints fill in over StormFillSeconds. */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0", ClampMax="1"))
	float StormFillAbove = 0.5f;

	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0"))
	float StormFillSeconds = 40.f;

	/** Deep trail: blowing snow halves its depth every this many seconds (nearly gone after ~5 min)... */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="1"))
	float TrailHalfLifeSeconds = 45.f;

	/** ...and this fast in a storm above StormFillAbove (nearly gone after ~40 s). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation", meta=(ClampMin="1"))
	float StormTrailHalfLifeSeconds = 7.f;

	/** Covers the whole trail map with "no trail" at opacity Amount (fills the trail in a little). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Deformation")
	TObjectPtr<UMaterialInterface> TrailFill;

	/** Print size: half length, half width, projection depth (cm). */
	UPROPERTY(EditAnywhere, Category="Snow Trail")
	FVector PrintHalfSize = FVector(16.f, 7.f, 20.f);

	/** A foot counts as planted in the lowest this fraction of its own up-down swing (measured per foot, so any skeleton or clip works)... */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0", ClampMax="1"))
	float PlantFraction = 0.3f;

	/** ...and lifted again this fraction of the swing above that. */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0", ClampMax="1"))
	float LiftHysteresis = 0.2f;

	/** Swing below this (cm) is treated as this, so a shuffling or standing foot's jitter never stamps prints. */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0.5"))
	float MinSwingCm = 4.f;

	/** Unused since 2026-11-20 (#46): the lowest/highest foot heights are now kept over two short windows (UpdateFoot), which
	 *  follow slopes and clip changes and forget an odd trace. Was: how fast they relaxed towards each other (cm/s). */
	UPROPERTY(EditAnywhere, Category="Snow Trail", meta=(ClampMin="0"))
	float SwingDriftCmPerSecond = 3.f;

	/** How far the body sinks into the softest snow (cm); hard crust, rock and props: none. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Sinking", meta=(ClampMin="0", ClampMax="60"))
	float MaxSinkCm = 12.f;

	/** Camps have trampled, packed snow: sinking is multiplied by this inside one. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Sinking", meta=(ClampMin="0", ClampMax="1"))
	float CampSinkMultiplier = 0.5f;

	/** How quickly the sink depth follows the ground under the player. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Sinking", meta=(ClampMin="0.1"))
	float SinkSpeed = 3.f;

	/** Softness (0 hard .. 1 deep powder) of the snow the player is standing on, 0 when not on snow. */
	float GetGroundSoftness() const { return GroundSoftness; }

	/** How far the player's body sinks into the ground of this hit (cm): MaxSinkCm x SnowSoftness, x CampSinkMultiplier
	 *  while the player is in camp; 0 when it is not the mountain's snow (IsSnow). Story people sink by the same rule. */
	float SinkDepthFor(const FHitResult& Ground) const;

	// ---- the drawn trench read back on the CPU (2026-11-21, #84: story people floated over the player's trail)

	/** The drawn snow against its collision at Location (cm: < 0 a print or the trench pushed it down, > 0 a bank of the
	 *  snow pushed out beside it), the way the landscape material draws it from TrailSoftMap (M_EverestLandscape_TrailDisp:
	 *  at most 18 cm deep, 7 cm banks, faded out towards the map's edge). The map lives on the GPU: small patches of it are
	 *  read back a few frames late, only round the places asked for with RequestTrailPatch. bOutKnown = false when no
	 *  fresh patch covers Location (0 is returned then). 0 and known while the trail is off. Rock and bare ice are the
	 *  caller's business (the material draws no trench there: IsSnow). Who's own patch is looked at first. */
	float TrailOffsetCm(const UObject* Who, const FVector& Location, bool* bOutKnown = nullptr) const;

	/** Keeps a patch of the trail map round Location read back for Who (~2.4 m square): re-read every TrailPatchEverySec,
	 *  sooner once Location nears its edge; forgotten 2 s after Who last asked. At most MaxTrailPatches askers at once. */
	void RequestTrailPatch(const UObject* Who, const FVector& Location);

	static constexpr int32 MaxTrailPatches = 10;
	static constexpr float TrailPatchEverySec = 0.15f;

	// ---- Footstep sounds (one per foot plant, chosen by the surface under the foot)
	/** Soft / wind-packed snow. Empty = Ultra Dynamic Sky's Snow_Compress recordings. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Footsteps")
	TArray<TObjectPtr<USoundBase>> SnowSteps;

	/** Crampons on bare glacier ice, hard crust and the seracs' ice. Empty = /Game/Audio/Footsteps/Step_Ice_*. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Footsteps")
	TArray<TObjectPtr<USoundBase>> IceSteps;

	/** Moraine rubble and rock. Empty = /Game/Audio/Footsteps/Step_Rubble_*. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Footsteps")
	TArray<TObjectPtr<USoundBase>> RubbleSteps;

	/** Crampons on an aluminium ladder rung. Empty = /Game/Audio/Footsteps/Step_Ladder_*. */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Footsteps")
	TArray<TObjectPtr<USoundBase>> LadderSteps;

	/** Footstep loudness at walking speed (sprinting is a little louder, standing still quieter). */
	UPROPERTY(EditAnywhere, Category="Snow Trail|Footsteps", meta=(ClampMin="0", ClampMax="2"))
	float FootstepVolume = 0.5f;

	UPROPERTY(EditAnywhere, Category="Snow Trail")
	FName LeftFootBone = TEXT("foot_l");

	UPROPERTY(EditAnywhere, Category="Snow Trail")
	FName RightFootBone = TEXT("foot_r");

	/**
	 *  How soft the snow is at a point, 0 = hard wind crust / ice, 1 = deep powder. Mirrors the landscape
	 *  material's zones (deep below ~6700 m and on gentle slopes, hard above ~7000 m and on steep ground)
	 *  so what you see, what you sink into and how fast you walk agree.
	 */
	static float SnowSoftness(const FVector& Location, const FVector& GroundNormal);

	/** Bare glacier ice / debris (matches Glacier.hlsl & TrailDisp.hlsl), where there is no snow to sink into. */
	static bool IsGlacierHard(const FVector& Location, float NormalZ = 1.f);

	/** The mountain itself: the landscape or one of the route detail tiles (not tents, props, ice meshes). */
	static bool IsTerrain(const FHitResult& Hit);

	/** Rock: the landscape's rock layer, or a rock face of a detail tile's collision mesh (needs the hit's face index). */
	static bool IsRock(const FHitResult& Hit);

	/** True when the hit is the mountain's snow (not its rock or glacier rubble/ice, not a prop). Rock on the detail
	 *  tiles comes from their collision faces (a rock physical material on rock triangles). A tile whose rock faces are
	 *  still loading (packaged game) is not snow yet (2026-11-20). */
	static bool IsSnow(const FHitResult& Hit);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

protected:

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:

	struct FFootState
	{
		FName Bone;
		bool bPlanted = true;
		bool bLeft = false;
		/** Height of the foot bone above the snow surface under it, last time it was measured (cm). */
		float Height = 0.f;
		/** Lowest / highest foot height over the last steps (cm), relaxing towards each other at SwingDriftCmPerSecond. */
		float Lowest = 1000.f;
		float Highest = -1000.f;
		/** Lowest / highest in the current window and the one before it (each about one foot cycle, 2026-11-20 #46). */
		float WindowLow = 1000.f;
		float WindowHigh = -1000.f;
		float PrevLow = 1000.f;
		float PrevHigh = -1000.f;
		float WindowAge = 0.f;
		/** How fast the foot moves, as a share of the walking speed (smoothed): ~0 planted, ~2 mid-swing. */
		float SpeedRatio = 0.f;
		/** The foot's own velocity (cm/s, smoothed): where it will land a moment from now. */
		FVector Velocity = FVector::ZeroVector;
		FVector LastLocation = FVector::ZeroVector;
		bool bHasLast = false;
		/** Seconds the lifted foot has been low enough to count as landed without having stopped yet. */
		float LowSeconds = 0.f;
		/** The ground under this foot is the mountain's snow (IsSnow on its own trace), and where that was measured. Only
		 *  then the foot presses a print / ploughs the trench (2026-11-20, #69: the body's ground decided for both feet,
		 *  and the sink kept the trench going ~1 s onto rock). */
		bool bOnSnow = false;
		FVector SnowCheckedAt = FVector::ZeroVector;
	};

	/** Samples the snow under the player and eases the body's sink depth towards it. */
	void UpdateSinking(float DeltaTime);
	/** A fallback step (foot height, cadence net): its sound now, and OnStep for that foot. */
	void PlayFootstep(const FHitResult& Hit, bool bLeft);
	/** OnStep, and the view rig's step bob (only for the locally controlled owner's own rig). */
	void BroadcastStep(bool bLeft, uint8 Surface);
	/** Which EYggStepSurface a set of footstep sounds stands for. */
	uint8 SurfaceOf(const TArray<TObjectPtr<USoundBase>>* Set) const;
	/** The foot of the last step: the cadence net, which has no foot, alternates from it. */
	bool bLastStepLeft = false;
	/** Notify steps wait for their boot to land before OnStep (the moment the crunch is heard). */
	struct FPendingStepEvent { double At = 0.0; bool bLeft = false; uint8 Surface = 0; };
	TArray<FPendingStepEvent> PendingStepEvents;
	float BaseTrailAreaCm = -1.f, BaseRecentreCm = -1.f;
	int32 AppliedQuality = -1;
public:
	/** Display setting (USettingsWidget): 0 off (no trail map, no trench), 1 normal (2.5 cm/texel), 2 high (1.25 cm/texel). */
	static void SetFootprintQuality(int32 Quality) { FootprintQuality = FMath::Clamp(Quality, 0, 2); }
	static int32 FootprintQuality;
private:
	float TimeSinceStep = 0.f;
	int32 CadenceSteps = 0;
	/** World time of the last foot-contact notify, and of each foot's last one (several blended clips send the same contact). */
	double LastNotifyTime = -100.0;
	double LastContactTime[2] = { -100.0, -100.0 };
	bool NotifiesActive() const;
	/** Which sounds suit the ground of this hit, and how long after a notify they start (sharp hits wait for the boot). */
	const TArray<TObjectPtr<USoundBase>>* PickStepSet(const FHitResult& Hit, float& OutDelay) const;
	void PlayStepFrom(const TArray<TObjectPtr<USoundBase>>& Set, const FVector& Location);
	struct FPendingStep { double At = 0.0; const TArray<TObjectPtr<USoundBase>>* Set = nullptr; FVector Location = FVector::ZeroVector; };
	TArray<FPendingStep> PendingSteps;

	/** Snow kicked off the boot: flies, lands on the step's ground plane, melts in (shrinks) and is gone. */
	struct FClump
	{
		FVector P = FVector::ZeroVector, V = FVector::ZeroVector, PlaneAt = FVector::ZeroVector, PlaneN = FVector::UpVector, Spin = FVector::ZeroVector, Squash = FVector::OneVector;
		FQuat R = FQuat::Identity;
		float Size = 1.f;        // cm across
		float Rest = -1.f;       // seconds since it landed (< 0 = still flying)
	};
	TArray<FClump> Clumps;
	UPROPERTY(Transient)
	TObjectPtr<class UInstancedStaticMeshComponent> ClumpInstances;
	int32 ClumpSlots = 0;
	bool bClumpsDirty = false;
	void KickClumps(const FVector& At, const FVector& Normal, const FVector& WalkDirection, float Softness);
	void TickClumps(float DeltaTime);
	void LoadDefaultFootsteps();
	int32 LastStepVariation = -1;
	/** Glacier rubble or bare ice (T_GlacierMask, below ~6000 m): no snow to sink into or leave prints in. */
	void UpdateFoot(FFootState& Foot, const FVector& WalkDirection, float DeltaTime);
	void StampPrint(const FHitResult& Hit, const FVector& WalkDirection, bool bLeft);
	void FillInPrints(float Seconds);

	/** Paints the legs into the trail map and keeps the map centred on the player. */
	void UpdateTrailMap(float DeltaTime);
	/** Lets blowing snow refill the deep trail a little (every FillInterval, so half floats can resolve the step). */
	void FillTrailMap(float DeltaTime);
	/** Moves the map's centre to the player, shifting what is already drawn so the trail stays in place. */
	void RecentreTrailMap(const FVector2D& NewCentre);
	void PublishTrailArea(bool bEnabled) const;
	/** Redraws TrailSoftMap from TrailMap. */
	void SoftenTrailMap();

	/** The pits are material displacement, which the virtual shadow map cache does not count as movement, so cached sun
	 *  shadow pages kept the shadows of old or filled-in pits (dark blocks cut along page edges, play-test 2026-11-14).
	 *  An invisible box (translucent, so it draws no shadow) steps across the trail area one cell a frame; each move
	 *  makes the cache redraw the pages under its old and new place, so every pit's shadow is at most ~1-2 s old. */
	void RefreshTrailShadows();

	UPROPERTY(Transient)
	TObjectPtr<class UStaticMeshComponent> ShadowRefresher;

	/** The refresher's cube and see-through material (referenced here so they are cooked). */
	UPROPERTY()
	TObjectPtr<class UStaticMesh> RefresherMesh;

	UPROPERTY()
	TObjectPtr<UMaterialInterface> RefresherMaterial;

	int32 RefreshCell = 0;
	float ShadowRefreshLinger = 0.f;

	UPROPERTY(Transient)
	TObjectPtr<UTextureRenderTarget2D> TrailScratch;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BrushInstance;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BlurInstance;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> FillInstance;

	float FillTimer = 0.f;

	/** Right and left boot (separate instances: canvas draws are batched, so one instance can't switch Mirror between them). */
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BootInstances[2];

	FVector2D TrailCentre = FVector2D::ZeroVector;
	bool bTrailReady = false;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UDecalComponent>> Pool;

	UPROPERTY(Transient)
	TObjectPtr<USkeletalMeshComponent> Body;

	FFootState Feet[2];
	/** Prints from other people (StampOtherFoot), drawn into the trail map for a few frames. */
	struct FOtherPrint { FVector2D At; float Yaw = 0.f; float Depth = 0.f; int32 Frames = 0; bool bLeft = false; };
	TArray<FOtherPrint> OtherPrints;
	int32 NextPrint = 0;
	bool bStormFilling = false;

	float GroundSoftness = 0.f;
	float TargetSink = 0.f;
	float CurrentSink = 0.f;
	float SinkCheckTimer = 0.f;

	/** One patch of TrailSoftMap being read back (GPU readback + results; defined in the .cpp, shared with the render thread). */
	struct FTrailPatch;
	struct FTrailPatchSlot
	{
		TWeakObjectPtr<const UObject> Who;
		TSharedPtr<FTrailPatch, ESPMode::ThreadSafe> Patch;
		/** Where and when Who last asked. */
		FVector2D AskedFor = FVector2D::ZeroVector;
		double AskedAt = -100.0;
	};
	TArray<FTrailPatchSlot> TrailPatches;
	/** Hands finished readbacks over, polls the ones in flight and sends new copies (after the trail map is drawn). */
	void TickTrailPatches();
	/** Lets a patch go on the render thread (its readback is an RHI resource that a queued command may still use). */
	static void ReleaseTrailPatch(TSharedPtr<FTrailPatch, ESPMode::ThreadSafe>& Patch);
	/** Bumped whenever the trail map is cleared or rescaled (footprint quality): older patches no longer describe it. */
	int32 TrailMapEpoch = 0;
};
