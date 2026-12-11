from django.shortcuts import redirect, render

ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
}

GOAL_DELTAS = {
    "lose": -400,
    "maintain": 0,
    "gain": 350,
}


def _bmi_category(bmi: float) -> str:
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25.0:
        return "Normal"
    if bmi < 30.0:
        return "Overweight"
    return "Obese"


def _build_plan(
    weight_kg: float,
    height_cm: float,
    age: int,
    sex: str,
    activity: str,
    goal: str,
) -> dict:
    height_m = height_cm / 100.0
    bmi = round(weight_kg / (height_m**2), 1)
    category = _bmi_category(bmi)

    bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + (5 if sex == "male" else -161)
    tdee = bmr * ACTIVITY_FACTORS.get(activity, 1.55)
    calories = max(1200, round(tdee + GOAL_DELTAS.get(goal, 0)))

    protein_mult = 2.0 if goal == "gain" else (1.8 if goal == "lose" else 1.6)
    protein_g = round(weight_kg * protein_mult)
    water_l = round(max(2.0, weight_kg * 0.035), 2)

    if goal == "lose" or bmi >= 27.5:
        split = {
            "name": "3-Day Full Body + Conditioning",
            "days": [
                {
                    "day": "Day A — Strength + Cardio",
                    "exercises": [
                        {"name": "Goblet / Barbell Squat", "sets": "4 × 8–10", "rpe": "8/10"},
                        {"name": "Incline Dumbbell Press", "sets": "3 × 10–12", "rpe": "8/10"},
                        {"name": "Cable Row", "sets": "3 × 10–12", "rpe": "8/10"},
                        {"name": "Brisk Walk / Row", "sets": "15–20 min", "rpe": "7/10"},
                    ],
                },
                {
                    "day": "Day B — Hinge + Core",
                    "exercises": [
                        {"name": "Romanian Deadlift", "sets": "4 × 8–10", "rpe": "8/10"},
                        {"name": "Lat Pulldown", "sets": "3 × 10–12", "rpe": "8/10"},
                        {"name": "Walking Lunges", "sets": "3 × 10/leg", "rpe": "8/10"},
                        {"name": "Plank + Leg Raises", "sets": "3 rounds", "rpe": "7.5/10"},
                    ],
                },
            ],
        }
    elif goal == "gain" or bmi < 18.5:
        split = {
            "name": "4-Day Upper / Lower Hypertrophy",
            "days": [
                {
                    "day": "Upper — Press, Row & Arms",
                    "exercises": [
                        {"name": "Barbell Bench Press", "sets": "4 × 6–8", "rpe": "8/10"},
                        {"name": "Chest-Supported Row", "sets": "4 × 8–10", "rpe": "8/10"},
                        {"name": "Overhead Press", "sets": "3 × 8–10", "rpe": "8/10"},
                        {"name": "Lateral Raises + Curls", "sets": "3 × 12–15", "rpe": "8.5/10"},
                    ],
                },
                {
                    "day": "Lower — Quad & Hamstring",
                    "exercises": [
                        {"name": "Barbell Back Squat", "sets": "4 × 6–8", "rpe": "8/10"},
                        {"name": "Leg Press", "sets": "3 × 10–12", "rpe": "8.5/10"},
                        {"name": "Lying Leg Curl", "sets": "3 × 12–15", "rpe": "8.5/10"},
                        {"name": "Standing Calf Raise", "sets": "4 × 12–15", "rpe": "8.5/10"},
                    ],
                },
            ],
        }
    else:
        split = {
            "name": "Push / Pull / Legs",
            "days": [
                {
                    "day": "Push — Chest, Shoulders, Triceps",
                    "exercises": [
                        {"name": "Bench Press", "sets": "4 × 6–10", "rpe": "8/10"},
                        {"name": "Lateral Raises", "sets": "4 × 12–15", "rpe": "8.5/10"},
                        {"name": "Tricep Pushdowns", "sets": "3 × 12–15", "rpe": "8.5/10"},
                    ],
                },
                {
                    "day": "Pull — Back & Biceps",
                    "exercises": [
                        {"name": "Lat Pulldown / Pull-Ups", "sets": "4 × 8–10", "rpe": "8/10"},
                        {"name": "Barbell / Cable Row", "sets": "3 × 8–12", "rpe": "8/10"},
                        {"name": "Incline Dumbbell Curl", "sets": "3 × 10–12", "rpe": "8.5/10"},
                    ],
                },
                {
                    "day": "Legs — Squat & Hinge",
                    "exercises": [
                        {"name": "Back Squat", "sets": "4 × 6–8", "rpe": "8/10"},
                        {"name": "Romanian Deadlift", "sets": "3 × 8–10", "rpe": "8/10"},
                        {"name": "Leg Curl + Core", "sets": "3 × 12–15", "rpe": "8/10"},
                    ],
                },
            ],
        }

    step = -0.5 if goal == "lose" else (0.3 if goal == "gain" else 0.0)
    labels = [f"Wk {i}" for i in range(1, 7)]
    weights = [round(max(35.0, weight_kg + step * i), 1) for i in range(6)]
    bmis = [round(w / (height_m**2), 1) for w in weights]

    return {
        "height_cm": height_cm,
        "weight_kg": weight_kg,
        "age": age,
        "sex": sex,
        "activity": activity,
        "goal": goal,
        "bmi": bmi,
        "bmi_category": category,
        "calories": calories,
        "protein_g": protein_g,
        "water_l": water_l,
        "split": split,
        "chart_labels": labels,
        "chart_weights": weights,
        "chart_bmis": bmis,
    }


def bmi_entry(request):
    error = None
    if request.method == "POST":
        try:
            height_cm = float(request.POST.get("height_cm", ""))
            weight_kg = float(request.POST.get("weight_kg", ""))
            age = int(request.POST.get("age", "22"))
            sex = request.POST.get("sex", "male")
            activity = request.POST.get("activity", "moderate")
            goal = request.POST.get("goal", "maintain")

            if height_cm <= 0 or weight_kg <= 0 or age < 10 or age > 100:
                error = "Enter valid positive height, weight, and age."
            else:
                request.session["plan"] = _build_plan(
                    weight_kg=weight_kg,
                    height_cm=height_cm,
                    age=age,
                    sex=sex,
                    activity=activity,
                    goal=goal,
                )
                return redirect("dashboard")
        except ValueError:
            error = "Please enter valid numbers."

    return render(request, "tracker/bmi_entry.html", {"error": error})


def dashboard(request):
    plan = request.session.get("plan")
    if not plan:
        return redirect("bmi_entry")
    return render(request, "tracker/dashboard.html", {"plan": plan})


def reset_plan(request):
    request.session.pop("plan", None)
    return redirect("bmi_entry")
