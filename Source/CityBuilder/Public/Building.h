// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Building.generated.h"

class UInstancedStaticMeshComponent;

UCLASS()
class CITYBUILDER_API ABuilding : public AActor
{
	GENERATED_BODY()
	
public:	
	// Sets default values for this actor's properties
	ABuilding();
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION(BlueprintCallable)
	void Generate();

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	TSet<FIntPoint> Cells;

	UPROPERTY(EditAnywhere, BlueprintReadWrite)
	float CellSize = 400.f;	


private:
	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Walls;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> OuterCorners;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> InnerCorners;
};
