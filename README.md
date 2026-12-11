# RBK Insights blog

Source and built output of https://rasoolbuxkhoso.com/blog/.

- `content/posts/` – articles (one Markdown file each), `content/img/` – Pinterest images
- `scripts/write_post.py` – writes the daily article with Claude Code and draws its pin image
- `scripts/blog.py` – builds `site/blog/` and the RSS feed `site/blog/feed.xml`
- `.github/workflows/daily-post.yml` – runs every morning and commits the result
- `deploy/pull.php` – runs on the web host by a scheduled task and installs `site/` into the live site

Pinterest reads the RSS feed and turns each new post into a Pin.
