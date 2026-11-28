# Disclaimer — use at your own risk

This repository is released under the [MIT License](LICENSE). The licence already says the software is
provided "AS IS", without warranty of any kind, and that the authors are not liable for any claim or
damages. This page says in plain words what that means for these skills. It does not change the licence;
if the two differ, the licence governs.

**Use these skills at your own responsibility.** An AI agent follows the instructions in a skill, and
agents make mistakes. You are responsible for what you let an agent do with your keys, your money and
your files.

## By skill

- **`jupiter-trading` — real money.** It can sign and send real transactions from your wallet. Leveraged
  positions can lose more than you expect, quickly, and can be liquidated. Its gates and scripted checks
  reduce mistakes; they do not make a trade safe or profitable. Nothing here is financial, investment or
  tax advice, and the authors do not recommend any trade. Use a wallet that holds only what you can afford
  to lose, and read every confirmation before you say yes. Jupiter, Solana and any RPC provider are
  third parties with their own terms and outages.
- **`illustrator`, `motion-studio`, `learning-material` — paid services.** They call Replicate and
  ElevenLabs with your keys and can create charges. The spend gates ask first, but you are billed by those
  services according to their own pricing. Check your usage and set limits on your accounts.
- **`learning-material`, `web-research` — information and education.** Research and course material can be
  wrong or out of date even after the fact checks. They do not replace a teacher, therapist, doctor or
  other professional. Check anything that matters against the cited sources. You are responsible for
  keeping a learner's personal details out of anything sent to outside services.
- **`publisher`, all skills — your files.** Scripts write files and run local tools (Node, ffmpeg, LaTeX,
  Python). Keep backups of anything you cannot recreate.

## General

- Review a skill's `SKILL.md` and scripts before installing it, as you would any code you run. Hermes also
  scans community skills before installing them; a clean scan is not a guarantee.
- Generated text, images, audio and video may be inaccurate, biased or infringing. You are responsible for
  checking them and for the licences, platform rules and laws that apply where you publish or use them.
- Third-party software is installed on your machine under its own licence (for example Remotion, which
  needs a licence for companies of more than 3 people; `@jup-ag/cli`, GPL-3.0, run as a separate program).
- Names of services and products belong to their owners. This project is independent and is not
  affiliated with or endorsed by Nous Research, Jupiter, Solana, Replicate, ElevenLabs or Remotion.
- Keep secrets out of git and out of prompts. Never commit `.env` files or wallet key files.

If you do not accept this, do not use the skills.
