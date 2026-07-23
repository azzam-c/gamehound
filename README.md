# GameHound

GameHound fetches recent Steam reviews for any given game and runs a multilabel text classifier, Bark, to help the user decide if the game in question is for them.

Bark assigns zero or more topic labels to every review:

- `reliability`: performance, optimization, crashes, bugs, stability, and frame rate
- `value`: pricing, content amount, DLC, microtransactions, and value for money
- `activity`: player population, matchmaking, community activity, lobbies, and servers

A review may receive multiple labels. Steam's `voted_up` field is kept as a separate recommendation signal; its not used as the BARK topic label.

## Run

```bash
pip install -r requirements.txt
python main.py
```

The initial classifier is trained from `bark_training_data.json`. Add reviewed examples to that file over time to improve the model. Each entry has this shape:

```json
{
  "text": "The game stutters and the servers are empty.",
  "labels": ["reliability", "activity"]
}
```

Use an empty label list for reviews that discuss none of the three BARK topics.

## Smoke test

```bash
python test_bark_model.py
```

This checks unseen reliability, value, activity, unrelated, and multi-topic examples.

## Plans for future

Current release version: v1.0.0
As of version 1.0.0, gamehound is still in its very early stages. 
My plans for future releases include a complete GUI, adding more labels 
for the multilabel pipeline, and a sort function in the UI to organize reviews 
based on labels.