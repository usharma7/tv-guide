# tv-guide

One TV guide file for a personal TiviMate setup. A GitHub Actions job runs daily, downloads guide files from
[EPGShare](https://epgshare01.online/epgshare01/), keeps only the channels in `channels.txt`, and saves `guide.xml.gz`.

Guide link: `https://raw.githubusercontent.com/usharma7/tv-guide/main/guide.xml.gz`

To change channels, regenerate `channels.txt`. To run it by hand: Actions → Update guide → Run workflow.
