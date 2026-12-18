# Riverside

The README loads artwork from the `umair-cards-update` branch. GitHub Actions checks for changes at minutes 13 and 43 of every hour. It only publishes a commit when an image or the palette changes. A failed refresh leaves the previous set of cards in place. Scheduled runs can be delayed, and GitHub can pause the schedule after 60 days of repository inactivity. Use **Actions → Refresh Riverside → Run workflow** for a manual update.

The artwork follows Varanasi time. Sunrise starts at 06:00, Dusk at 16:00 and Moonlight at 19:00. The next refresh changes the banner and cards. The GitHub profile picture, bio and pinned items are managed separately.

The riverfront windows show GitHub’s public contribution calendar. The language chart counts public repositories with a primary language, excluding this profile. The technology strip uses file paths in the six featured projects. Git is included for all projects. Dexor and Flash Share link to their latest stable releases. The commit feed tracks each default branch. The build widget checks each default branch’s latest commit against its build workflow. It accepts push and manual runs and ignores pull requests. Flash Share builds on tags, so its latest stable release also qualifies when the commit matches the tip of `master`. If the current commit has no matching build, the widget shows “no build”.

Run `python3 refresh.py` with Python 3.11 or newer to render the cards locally. The generator uses public GitHub data and the Python standard library. No personal token is required.

## Credits

Original Varanasi illustrations and charts with Pixelify Sans and Space Grotesk. Technology marks come from [Devicon](https://github.com/devicons/devicon) and belong to their owners. The [profile README gallery](https://github.com/abhisheknaiidu/awesome-github-profile-readme) provided inspiration, including [Thomas](https://github.com/thmsgbrt), [Simon Willison](https://github.com/simonw) and [Livio Brunner](https://github.com/BrunnerLivio).
