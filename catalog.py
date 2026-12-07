"""Offline iPhone catalog. Storage options follow Apple's model reference.

Reference: https://support.apple.com/pt-br/108044 (2026-11-27).
This is a model list, not an inventory or availability statement.
"""
CATALOG = {}


def _add(models, capacities):
    for model in models:
        CATALOG[model] = capacities.split(",")


_add(["iPhone 18 Pro", "iPhone 18 Pro Max", "iPhone Duo"], "256 GB,512 GB,1 TB,2 TB")
_add(["iPhone 17", "iPhone 17e"], "256 GB,512 GB")
_add(["iPhone 17 Pro", "iPhone Air"], "256 GB,512 GB,1 TB")
_add(["iPhone 17 Pro Max"], "256 GB,512 GB,1 TB,2 TB")
_add(["iPhone 16", "iPhone 16 Plus", "iPhone 16e", "iPhone 15", "iPhone 15 Plus", "iPhone 14", "iPhone 14 Plus", "iPhone 13", "iPhone 13 mini"],
     "128 GB,256 GB,512 GB")
_add(["iPhone 16 Pro", "iPhone 15 Pro", "iPhone 14 Pro", "iPhone 14 Pro Max", "iPhone 13 Pro", "iPhone 13 Pro Max"],
     "128 GB,256 GB,512 GB,1 TB")
_add(["iPhone 16 Pro Max", "iPhone 15 Pro Max"], "256 GB,512 GB,1 TB")
_add(["iPhone 12", "iPhone 12 mini", "iPhone 11", "iPhone SE (3ª geração)", "iPhone SE (2ª geração)"],
     "64 GB,128 GB,256 GB")
_add(["iPhone 12 Pro", "iPhone 12 Pro Max"], "128 GB,256 GB,512 GB")
_add(["iPhone 11 Pro", "iPhone 11 Pro Max", "iPhone XS", "iPhone XS Max"], "64 GB,256 GB,512 GB")
_add(["iPhone XR"], "64 GB,128 GB,256 GB")
_add(["iPhone X"], "64 GB,256 GB")
_add(["iPhone 8", "iPhone 8 Plus"], "64 GB,128 GB,256 GB")
_add(["iPhone 7", "iPhone 7 Plus"], "32 GB,128 GB,256 GB")

# Newest first, as shown in the dropdowns.
MODEL_OPTIONS = [
    "iPhone 18 Pro Max", "iPhone 18 Pro", "iPhone Duo", "iPhone 17e",
    "iPhone 17 Pro Max", "iPhone 17 Pro", "iPhone 17", "iPhone Air",
    "iPhone 16e", "iPhone 16 Pro Max", "iPhone 16 Pro", "iPhone 16 Plus", "iPhone 16",
    "iPhone 15 Pro Max", "iPhone 15 Pro", "iPhone 15 Plus", "iPhone 15",
    "iPhone 14 Pro Max", "iPhone 14 Pro", "iPhone 14 Plus", "iPhone 14",
    "iPhone SE (3ª geração)",
    "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13", "iPhone 13 mini",
    "iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12", "iPhone 12 mini",
    "iPhone SE (2ª geração)",
    "iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11",
    "iPhone XR", "iPhone XS Max", "iPhone XS", "iPhone X",
    "iPhone 8 Plus", "iPhone 8", "iPhone 7 Plus", "iPhone 7"]

NO_TRADE = "Sem aparelho na troca"


def capacity_options(model):
    return list(CATALOG.get(model, ["32 GB", "64 GB", "128 GB", "256 GB", "512 GB", "1 TB", "2 TB"]))
