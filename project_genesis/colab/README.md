# Training on a free GPU (Google Colab)

Your Docker container trains fine on CPU for this small model, but a free
GPU trains it much faster and lets you go bigger. This uses **Google
Colab**, which is free, browser-only, and needs nothing installed on your
Windows machine besides a browser and a Google account.

(If you specifically want **Kaggle Notebooks** instead: the process is the
same, the notebook itself works there almost unchanged. Kaggle's upload
widget is `kagglehub`/file browser instead of `google.colab.files` -- say
so and I'll adjust the two upload/download cells for it.)

## Step 1 — Zip your project

In PowerShell, from the folder *containing* `project_genesis`:

```powershell
Compress-Archive -Path .\project_genesis -DestinationPath project_genesis.zip -Force
```

(Re-run this any time you've added more `.txt` files to `data/corpus/` and
want Colab to train on the updated set.)

## Step 2 — Open the notebook in Colab

1. Go to https://colab.research.google.com
2. `File` -> `Upload notebook` -> upload `colab/train_genesis_brain.ipynb`
   from your project folder.
3. `Runtime` -> `Change runtime type` -> `Hardware accelerator: T4 GPU` -> `Save`.
4. Run each cell top to bottom. When it prompts for a file, upload the
   `project_genesis.zip` from Step 1.

Training with the notebook's default settings (bigger model, more steps
than the CPU default, since GPU time is fast) should take a few minutes on
a free T4. Watch the printed loss — it should trend down.

## Step 3 — Download the trained brain

The last training cell automatically downloads `trained_brain.zip` to your
computer's normal Downloads folder. It contains `model.pt` and
`vocab.json` — the trained weights and vocabulary, nothing else.

## Step 4 — Load it into your local Docker setup

Your trained brain lives in the `genesis_brain_data` Docker volume (not a
plain folder), so getting files into it takes one `docker run` command
using a small helper container. In PowerShell, from your project folder,
after extracting `trained_brain.zip` (e.g. into `.\trained_brain\`):

```powershell
docker run --rm `
  -v project_genesis_genesis_brain_data:/app/data/brain `
  -v ${PWD}\trained_brain:/host `
  alpine sh -c "cp /host/model.pt /host/vocab.json /app/data/brain/"
```

Then just chat — it'll pick up the new weights automatically:

```powershell
docker compose run --rm genesis python -m genesis.brain.chat
```

**Note on the volume name:** `project_genesis_genesis_brain_data` is what
Docker Compose named it based on your folder name (`project_genesis`). If
you renamed the folder, confirm the actual name first with:

```powershell
docker volume ls
```
