# Dataset source and license record

No dataset images are currently present in `dataset/raw/`. Do not report these candidate sources as downloaded or used for training.

| Intended use | Candidate source | License/status |
|---|---|---|
| Cattle and buffalo | [Cows and Buffalo Computer Vision dataset](https://www.kaggle.com/datasets/raghavdharwal/cows-and-buffalo-computer-vision-dataset) | Kaggle page located; license and exact class annotations must be checked on the dataset's Data Card before use. |
| Other animals | [Image Classification - 64 Classes - Animal](https://www.kaggle.com/datasets/anthonytherrien/image-classification-64-classes-animal) | Page describes cow, buffalo and other animal folders; license must be checked before use. |
| Other animals | [Dogs & Cats Images](https://www.kaggle.com/datasets/chetankv/dogs-cats-images) | Kaggle page reports CC0; verify current Data Card and attribution details before use. |

Download only after reviewing the source's license and usage terms. Keep the original archive and record the exact dataset version, download date, license, attribution, and which source folders were mapped into each project class. Do not map cow/cattle and water-buffalo folders based only on filenames without inspecting the dataset labels.

## Local acquisition

Install the CLI with `python -m pip install kaggle`, then configure it locally using [Kaggle's API instructions](https://www.kaggle.com/docs/api). In PowerShell, for example:

```powershell
kaggle datasets download -d raghavdharwal/cows-and-buffalo-computer-vision-dataset -p "$env:TEMP\animal-dataset" --unzip
```

Download into a temporary directory (not directly into a project class folder), inspect the extracted labels and license, then copy only verified images into `raw/cattle/`, `raw/buffalo/`, and `raw/other/`. Never put Kaggle credentials in this repository. The project intentionally does not download or re-label a dataset automatically because the license and label mapping have not yet been verified.
