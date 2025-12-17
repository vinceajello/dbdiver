
import os
import shutil
from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader
import pandas as pd

from dotenv import load_dotenv

load_dotenv()

from examples_data import similars, differents

data = similars + differents

df = pd.DataFrame(data, columns=["text1", "text2", "label"])

train_examples = [
    InputExample(texts=[row.text1, row.text2], label=row.label)
    for _, row in df.iterrows()
]

train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=4, num_workers=0)

model_dir = "./finetuning/custom_embedding_model"
if os.path.exists(model_dir):
    shutil.rmtree(model_dir)

embedding_model_name = os.getenv('EMBEDDING_MODEL', None)
model = SentenceTransformer(embedding_model_name)

train_loss = losses.CosineSimilarityLoss(model)

model.fit(
    train_objectives=[(train_dataloader, train_loss)],
    epochs=3,
    warmup_steps=10,
    show_progress_bar=True
)

model.save(model_dir)

print(f"Fine-tuning completed. Model saved in {model_dir}")
