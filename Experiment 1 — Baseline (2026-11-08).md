# Experiment 1 — Baseline (2026-11-08)

Status: being planned with Sid, one part at a time. Nothing built yet.

## Background

- **The problem.** Robots handle hard, rigid objects well and soft, fragile objects badly, because they do not know how much force each object needs. Too little force and it slips; too much and it is damaged.
- **Why a baseline.** Before testing any LLM, we need to know how far a plain system with no LLM gets. Every later experiment is compared against this one.
- **What Exp 2 showed (30 Oct, rerun 2 Nov; not verified).** A material classifier reading text descriptions scored 51.1% clean (lifted without damage). With the true properties plus the force formula (the oracle), it scored 99.4%. So the formula works when the properties are right; the weak part is knowing the properties.

## Foreground: what experiment 1 is

**Pipeline:** camera → material classifier → lookup table → physics formula → action. No LLM anywhere.

| Part | What it does | Decision |
|---|---|---|
| 1. Camera | Takes a picture of the object | **Real images** (decided 8 Nov). Simulation renders do not show real material texture, so a classifier trained on them would learn colours and shapes, not materials. Simulation is used only for the physics. Train on real photos; test in MuJoCo by pairing each simulated object with held-out real photos of the same object (classifier reads the real photo, MuJoCo runs the physics). Testing on MuJoCo renders rejected: the classifier would fail on the render's look, not the material. |
| 2. Material classifier | Names the material from the picture | **Train our own image model** if a suitable real-image material dataset exists (decided 8 Nov). Dataset search not done yet. |
| 3. Lookup table | Material → average properties (mass, friction, damage limit) | Not decided: textbook values or Squash / CTU property data. |
| 4. Physics formula | Properties → force window | Not discussed yet. Starting point: lowest force F_min ≈ m(g+a)/(2μ) plus a margin; highest from the damage limit. |

**Known weakness (why it is the baseline):** the table holds one average per material, so two different sponges get the same force.

## Still open

- Real-image material dataset: does one exist?
- Source of the lookup table.
- Formula details.
- Objects: Exp 2's 36 or the ~100-object list.
- Scoring: carried over from Exp 2 (clean %, train and test on different objects) unless changed.
