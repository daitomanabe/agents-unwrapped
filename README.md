# agents-unwrapped

**A year in review of your coding agents, across all of your machines.**

This is an idea with less than 200 lines of Python and one HTML page. It is meant to be taken apart: copy it, hand it to your own coding agent, and make something else out of it.

> **Kept minimal on purpose.** Everyone will adjust it their own way, so this repository holds only the idea. The full project, with its cards and animation, is here: **[Agent Year Review](https://projects.daito.ws/agent-year-review/en/)**.

[日本語](#日本語)

## The idea

1. **Your agents already keep a diary.** Claude Code and Codex write every session to your home folder. A year of work is sitting there.
2. **Read each machine once, over ssh.** `recap.py` sends itself through stdin, so nothing is installed on the other machines.
3. **Count each session once.** Logs get copied between machines. The same session id is one session: keep the longer copy.
4. **Make one small JSON file.** Everything after that is up to you: cards, a poster, a video, a song.

## Use

```bash
python3 recap.py                          # this machine
python3 recap.py my-laptop user@server    # and others you can ssh into
python3 recap.py --names                  # with your project names
open index.html                           # click, or use the arrow keys
```

Python 3.9+, standard library only. `zstd` is used for compressed Codex logs, when it is there.

## Make it yours

> Read `recap.py` and `index.html`. Add the tools I use to `TOOLS`. Then design the cards in my style, and export them as a vertical video.

## Before you share

- No conversation text is collected. Project names are left out unless you ask with `--names`. Look at `wrapped.json` before you post. Git ignores `wrapped.*`, images, video and sound.
- Only read machines that are yours.
- Agents delete old logs (Claude Code after 30 days by default), so a year may be incomplete. Keep the logs longer, or run this every month.
- The numbers are rough. They come from logs, not invoices. Tokens include cached reads. A forked Codex session starts with a copy of its parent; that copy is not counted again.

Not affiliated with any of the tools named here. MIT License.

## 日本語

AI のエージェントとの 1 年を、自分の全部のマシンから数えて振り返るための、最小のアイデアです。200 行に満たない Python と、HTML が 1 枚だけあります。そのまま使うより、自分のエージェントに渡して、好きな形に作り替えてください。

> **あえてミニマムにしています。** みなさんがそれぞれ自由に調整すると思うので、この repo には考え方だけを置きました。元のプロジェクトのカードとアニメーションは、プロジェクトのページ **[Agent Year Review](https://projects.daito.ws/agent-year-review/)** で見られます。

1. **記録はもう手元にあります。** Claude Code と Codex は、会話の記録をホームのフォルダに残しています
2. **ssh で 1 台ずつ読みます。** `recap.py` が自分自身を標準入力で送るので、相手のマシンには何も入れません
3. **同じセッションは 1 回だけ数えます。** 記録はマシンの間で写されるので、同じ ID なら長いほうを残します
4. **小さい JSON を 1 つ作ります。** そこから先は自由です。カード、ポスター、動画、曲

会話の文は集めません。プロジェクトの名前は、`--names` を付けたときだけ入ります。人に見せる前に `wrapped.json` を確かめてください。
