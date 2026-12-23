// Fill out your copyright notice in the Description page of Project Settings.

#include "Building.h"
#include "Components/InstancedStaticMeshComponent.h"

// Sets default values
ABuilding::ABuilding() {
  // Set this actor to call Tick() every frame.  You can turn this off to
  // improve performance if you don't need it.
  PrimaryActorTick.bCanEverTick = true;
  RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

  Walls = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Walls"));
  OuterCorners = CreateDefaultSubobject<UInstancedStaticMeshComponent>(
      TEXT("OuterCorners"));
  InnerCorners = CreateDefaultSubobject<UInstancedStaticMeshComponent>(
      TEXT("InnerCorners"));

  Walls->SetupAttachment(RootComponent);
  OuterCorners->SetupAttachment(RootComponent);
  InnerCorners->SetupAttachment(RootComponent);
}

void ABuilding::OnConstruction(const FTransform &Transform) {
  Super::OnConstruction(Transform);
  Generate();
}

void ABuilding::Generate() {
  Walls->ClearInstances();
  OuterCorners->ClearInstances();
  InnerCorners->ClearInstances();

  // Tous les sommets touchés par au moins une case
  TSet<FIntPoint> Vertices;
  for (const FIntPoint &Cell : Cells) {
    Vertices.Add(Cell);
    Vertices.Add(Cell + FIntPoint(1, 0));
    Vertices.Add(Cell + FIntPoint(0, 1));
    Vertices.Add(Cell + FIntPoint(1, 1));
  }

  const FIntPoint Offsets[4] = {FIntPoint(-1, -1), FIntPoint(0, -1),
                                FIntPoint(0, 0), FIntPoint(-1, 0)};

  for (const FIntPoint &Vertex : Vertices) {
    int32 Mask = 0;
    for (int32 i = 0; i < 4; ++i) {
      if (Cells.Contains(Vertex + Offsets[i])) {
        Mask |= (1 << i);
      }
    }
    const int32 Count = FMath::CountBits(Mask);
    const bool bDiagonal = (Mask == 5 || Mask == 10);
    const FVector Location(Vertex.X * CellSize, Vertex.Y * CellSize, 0.f);

    auto Add = [&Location](UInstancedStaticMeshComponent *Comp, int32 Turns) {
      Comp->AddInstance(FTransform(FRotator(0.f, Turns * 90.f, 0.f), Location));
    };
    for (int32 i = 0; i < 4; i++) {
      const bool bSet = (Mask & (1 << i)) != 0;
      const bool bNextSet = (Mask & (1 << ((i + 1) % 4))) != 0;

      if (bSet && (Count == 1 || bDiagonal))
        Add(OuterCorners, i);
      else if (Count == 2 && !bDiagonal && bSet && bNextSet)
        Add(Walls, i);
      else if (Count == 3 && !bSet)
        Add(InnerCorners, (i + 2) % 4);
    }
  }
}
