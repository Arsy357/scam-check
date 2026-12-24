# Product plan

**Verglas warns Malaysians about scam messages before they tap, in Malay and English, without their messages leaving the phone.**

As of December 2026.

## Why there is room

| | Works on | Gap |
| --- | --- | --- |
| [AntiScam Pango](https://techrepublic.com/article/news-singapore-antiscam-pango-scam-detection-apac/), Singapore's GovTech | WhatsApp, Telegram, SMS | English only, needs 6 GB of memory, no accuracy published |
| [Google Messages](https://blog.google/security/staying-one-step-ahead-strengthening-androids-lead-in-scam-protection/) | SMS and RCS | Not WhatsApp. Malay is not among the languages Google names |
| WhatsApp's own alerts | WhatsApp | In testing, inside WhatsApp only |
| [Semak Mule](https://semakmule.rmp.gov.my), Malaysian police | Account and phone numbers | You must look each one up. It does not read messages |

The problem is large: police recorded RM2.97 billion lost to online scams in 2025 ([The Star](https://www.thestar.com.my/news/nation/2026/06/15/online-scam-cases-surge-87-to-66204-so-far-this-year-says-igp)).

## What we bet on

1. **Mixed Malay and English**, the way people really write.
2. **Any phone.** Small rules, no large model, Android 8 and up.
3. **Privacy you can check.** The app has no internet permission, and every build proves it.
4. **Published accuracy**, including what we miss.

## What we will not do

- Read all messages on a server. It would be easier to build and impossible to trust.
- Call anything "safe". We only say when we found nothing.
- Give legal or financial advice, or promise to get money back. We send people to 997 and their bank.
- Sell data.

## Stages

Each stage has to pass before the next one starts.

| Stage | Pass mark |
| --- | --- |
| 1. Works | Warns on a real phone, for WhatsApp, Telegram and SMS |
| 2. Accurate | At least 300 real messages, shared with consent. Catches 80% of scams, with a false alarm on fewer than 1 in 200 normal messages |
| 3. Trusted | 50 testers. At least 60% still have it on after 30 days |
| 4. Paid pilot | One bank, telco or insurer pays to offer it to its customers |

If stage 3 fails, stop and find out why. Do not add features.

**The number to watch:** false alarms per person per week. One wrong warning about someone's real bank costs more trust than one missed scam.

## Who pays

People should not pay to be safe. Banks, telcos and insurers already carry the cost of scams, and could offer Verglas inside their own apps. This is a guess until one of them agrees to a pilot, so talk to five before stage 3.

## Biggest risks

| Risk | What we do |
| --- | --- |
| WhatsApp or Google ships this in Malay | Move faster on Malay, and sell to companies rather than chase downloads |
| Too many false alarms | Medium warnings only for unknown numbers, "I trust this chat", measure every week |
| Google Play refuses notification access | Explain it on the first screen, ask for nothing else, apply early |
| Scammers copy the rules and avoid them | Keep adding real examples. Later, a small on-device model |
| People relax because "the app didn't warn me" | Say clearly, on the first screen, that it won't catch everything |

Play Protect in Malaysia [blocks apps like this](https://blog.google/intl/en-my/company-news/technology/google-launches-enhanced-protection-in-google/) when they are installed from a browser or a chat, so the Play Store is the only realistic way to reach people.

## Needs a person, not code

- A lawyer to review privacy, wording and liability
- A registered business before any contract
- An outside security test before stage 3
- Testers, and messages they agree to share
