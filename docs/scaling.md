# Scaling

Built as a small demo on free plans. This is what limits it and what would change.

| Part | Today | First limit | Next step |
| --- | --- | --- | --- |
| Request limits | Counted in memory | Wrong once there are two copies | Shared store such as Redis |
| Links | Cloudflare free plan | 10 minutes of browser time a day | Paid plan, and reuse results for the same link |
| Files | E2B starter credit | $100, once | Pay per second, and reuse results by fingerprint |
| Large files | Over 4 MB, only the name and fingerprint are checked | Many apps are bigger | Upload straight to private storage, then to the sandbox |
| Waiting | The request stays open until done | Slow pages hold connections | A queue with a progress screen |
| Model | Gemini free tier | Daily quota, and content may be used for training | Paid tier, with a second provider as backup |

## Before real users

1. Measure accuracy on real, consented messages, not only made-up ones.
2. Use a paid model tier that does not train on what people send.
3. Have someone outside the project review the safety advice.
4. Replace the VirusTotal free key, which does not allow commercial use.
