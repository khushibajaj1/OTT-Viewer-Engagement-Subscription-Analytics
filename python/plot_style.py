"""plot_style.py - one purple chart theme shared by every notebook."""
import matplotlib.pyplot as plt
import seaborn as sns

PURPLE = "#7C3AED"
VIOLET = "#A78BFA"
DARK = "#1E1B4B"

def apply_theme():
    sns.set_theme(style="whitegrid")
    plt.rcParams.update({
        "figure.figsize": (10, 4.5),
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.edgecolor": DARK,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })