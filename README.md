# Brain Talk Show studio

Render and publish pipeline for **Brain Talk Show**, a cartoon series about the psychology of you and the people around you
(love and couples, family, habits, focus, stress, memory, money, brain myths and weird brain facts).

Every episode is a 35-40 second vertical short with the same shape:
hook, the study, *Not this*, *Do this*, why it works, a quick recap and a question for the comments.

- `studio/writer.py` writes the episode script from a topic list, built on real, well-replicated studies
- `studio/voice.py` reads it with an offline voice model
- `studio/engine.py` + `studio/draw.py` draw the 2D cartoon (cairo) and render the video
- `studio/run.py` handles the owner's approval in Telegram and publishes to YouTube and Facebook at fixed times
- `.github/workflows/studio.yml` runs it on GitHub Actions

Channel: [YouTube @braintalkshow](https://www.youtube.com/@braintalkshow) · [Facebook](https://www.facebook.com/braintalkshow)
