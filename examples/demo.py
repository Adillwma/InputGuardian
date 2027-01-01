"""The original demo, rewritten. Run it with: uv run examples/demo.py"""

from inputguardian import InputCancelled, ask_choice, ask_float, ask_int


def main() -> None:
    option = ask_choice("Menu option", ["a", "b", "c", "d"])
    steps = ask_int("Number of steps taken", min=1)
    displacement = ask_float("Displacement from the midpoint of the fall")
    seconds = ask_float("Time taken to fall, in seconds", greater_than=0)
    print(f"{option=} {steps=} {displacement=} {seconds=}")

    try:
        while True:
            printing = ask_choice("Printing option", ["a", "b", "c"], exit_on="r")
            print(f"Printing with option {printing}")
    except InputCancelled:
        print("Goodbye")


if __name__ == "__main__":
    main()
