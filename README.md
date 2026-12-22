# Coding Fearlessly

This repository contains data for my blog. It's automatically transformed by [Jekyll](https://github.com/jekyll/jekyll) into a static site whenever I push this repository to GitHub.

## Local development

Use the Ruby version in `.ruby-version`, then run

```sh
bundle install
bundle exec jekyll serve --livereload
```

Use `bundle exec jekyll serve --future --livereload` to include future posts. Edit `assets/css/default.css`
directly. GitHub Pages serves this stylesheet without Sass compilation.

## Checks

Build the site and check internal links, page landmarks, the feed and sitemap
with Python 3.9 or later.

```sh
bundle exec jekyll build
python3 script/check_site.py
```

Pass a previous build directory as an optional argument to check that no HTML
pages disappeared and that the archive links match in order.

The homepage shows the five latest entries automatically. Edit the ordered
`selected` list in `index.html` to feature other posts by permalink. Set `reflection_year: 2025` in a post’s
front matter to include it in the annual reflections list, archive filter and
year-to-year navigation.

## Cover images

Save the original as `assets/images/name.jpg` and set `background: name` in the
post. On macOS, a local Jekyll build or preview uses `sips` to create a mobile
copy in `assets/images/small/`. Commit that copy with the original. GitHub Pages
serves these files directly and falls back to the original if no copy exists.

## License

The following directories and their contents are Copyright Mindaugas Mozūras. You may not reuse anything therein without my permission:

* _posts/
* images/
