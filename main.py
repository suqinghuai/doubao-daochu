"""Convert Doubao exported Markdown chat records to standalone HTML files."""

from __future__ import annotations

import html
import json
import os
import re
import sys
from copy import copy
from pathlib import Path
from typing import Any

import markdown
from openpyxl import Workbook
from openpyxl.styles import Font


if os.name == "nt":
	import msvcrt


SPEAKER_PATTERN = re.compile(r"^(我|豆包)\s*:\s?(.*)$")


def get_app_dir() -> Path:
	"""Return the directory containing the script or packaged executable."""
	file_dir = os.path.dirname(os.path.abspath(__file__))
	if getattr(sys, "frozen", False):
		return Path(os.path.dirname(os.path.abspath(sys.executable)))
	return Path(file_dir)


def wait_for_exit() -> None:
	print("\n处理完成，请按任意键退出...", end="", flush=True)
	if os.name == "nt":
		msvcrt.getch()
	else:
		input()


def find_image_url(value: Any) -> str | None:
	"""Find the first image URL in a nested Doubao entity object."""
	if isinstance(value, dict):
		for key, child in value.items():
			if key in {"url", "image_url"} and isinstance(child, str) and child.startswith(("http://", "https://")):
				return child
			result = find_image_url(child)
			if result:
				return result
	elif isinstance(value, list):
		for child in value:
			result = find_image_url(child)
			if result:
				return result
	return None


def parse_messages(source: str) -> list[dict[str, str | None]]:
	"""Split a Doubao export into speaker blocks while retaining Markdown text."""
	messages: list[dict[str, str | None]] = []
	current: dict[str, str | None] | None = None
	body: list[str] = []

	def finish_message() -> None:
		nonlocal current, body
		if current is None:
			return
		current["content"] = "\n".join(body).strip()
		messages.append(current)
		current = None
		body = []

	for line in source.splitlines():
		match = SPEAKER_PATTERN.match(line)
		if match:
			finish_message()
			speaker, payload = match.groups()
			current = {"speaker": speaker, "content": "", "image_url": None}
			if payload.lstrip().startswith("{"):
				try:
					entity = json.loads(payload)
				except json.JSONDecodeError:
					body.append(payload)
				else:
					current["image_url"] = find_image_url(entity)
			else:
				body.append(payload)
		elif current is not None:
			body.append(line)

	finish_message()
	return messages


def render_message(message: dict[str, str | None]) -> str:
	speaker = str(message["speaker"])
	content = str(message["content"] or "")
	image_url = message["image_url"]
	image_html = ""
	if image_url:
		safe_url = html.escape(image_url, quote=True)
		image_html = f'<p class="message-image"><img src="{safe_url}" alt="聊天记录中的图片"></p>'
	rendered_content = markdown.markdown(
		content,
		extensions=["extra", "fenced_code", "nl2br", "sane_lists"],
		output_format="html5",
	)
	message_class = "user" if speaker == "我" else "assistant"
	return (
		f'<article class="message message-{message_class}">'
		f'<div class="speaker">{html.escape(speaker)}</div>'
		f'<div class="content">{image_html}{rendered_content}</div>'
		"</article>"
	)



def plain_message_content(message: dict[str, str | None]) -> str:
	"""Return message text for formats that cannot embed the original image."""
	content = str(message["content"] or "")
	if message["image_url"]:
		return f"[图片]\n{content}" if content else "[图片]"
	return content


def build_json(title: str, source: str) -> str:
	messages = [
		{"speaker": message["speaker"], "content": plain_message_content(message)}
		for message in parse_messages(source)
	]
	return json.dumps({"title": title, "messages": messages}, ensure_ascii=False, indent=2) + "\n"


def build_excel(title: str, source: str, output_path: Path) -> None:
	workbook = Workbook()
	worksheet = workbook.active
	worksheet.title = "聊天记录"
	worksheet.append(["序号", "说话人", "内容"])
	for cell in worksheet[1]:
		cell.font = Font(bold=True)
	for index, message in enumerate(parse_messages(source), start=1):
		worksheet.append([index, message["speaker"], plain_message_content(message)])
	for row in worksheet.iter_rows(min_row=2, min_col=3, max_col=3):
		alignment = copy(row[0].alignment)
		alignment.wrap_text = True
		alignment.vertical = "top"
		row[0].alignment = alignment
	worksheet.freeze_panes = "A2"
	worksheet.auto_filter.ref = worksheet.dimensions
	worksheet.column_dimensions["A"].width = 8
	worksheet.column_dimensions["B"].width = 12
	worksheet.column_dimensions["C"].width = 100
	workbook.save(output_path)


def build_html(title: str, source: str) -> str:
	messages = parse_messages(source)
	message_html = "\n".join(render_message(message) for message in messages)
	safe_title = html.escape(title)
	return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <style>
	:root {{ color-scheme: light; font-family: "Noto Sans SC", "Microsoft YaHei", sans-serif; }}
	* {{ box-sizing: border-box; }}
	body {{ margin: 0; background: #f3f5f7; color: #20252b; line-height: 1.7; }}
	main {{ width: min(920px, calc(100% - 32px)); margin: 32px auto; }}
	h1 {{ margin: 0 0 24px; font-size: 1.45rem; font-weight: 650; }}
	.message {{ max-width: 86%; margin: 16px 0; padding: 14px 18px; border: 1px solid #dfe4e8; border-radius: 10px; background: #fff; box-shadow: 0 2px 8px rgb(30 40 50 / 5%); }}
	.message-user {{ margin-left: auto; background: #e8f4ed; border-color: #c8e3d1; }}
	.speaker {{ margin-bottom: 5px; color: #63717b; font-size: .82rem; font-weight: 650; }}
	.content > :first-child {{ margin-top: 0; }}
	.content > :last-child {{ margin-bottom: 0; }}
	.content pre {{ overflow-x: auto; padding: 12px; border-radius: 6px; background: #20252b; color: #f4f6f8; }}
	.content code {{ padding: 2px 4px; border-radius: 4px; background: #edf0f2; }}
	.content pre code {{ padding: 0; background: transparent; }}
	.content blockquote {{ margin-left: 0; padding-left: 14px; border-left: 3px solid #8eb69a; color: #59656d; }}
	.content table {{ display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; }}
	.content th, .content td {{ padding: 6px 10px; border: 1px solid #d7dde1; text-align: left; }}
	.message-image {{ margin: 0 0 12px; }}
	.message-image img {{ display: block; max-width: min(100%, 560px); height: auto; border-radius: 6px; }}
	@media (max-width: 600px) {{ main {{ width: min(100% - 20px, 920px); margin: 20px auto; }} .message {{ max-width: 94%; padding: 12px 14px; }} }}
  </style>
</head>
<body><main>
  <h1>{safe_title}</h1>
  {message_html}
</main></body>
</html>
"""


def convert_file(input_path: Path, output_dir: Path, file_format: str = "html", overwrite: bool = False) -> Path:
	suffix = "xlsx" if file_format == "excel" else file_format
	output_path = output_dir / f"{input_path.stem}.{suffix}"
	if output_path.exists() and not overwrite:
		raise FileExistsError(f"输出文件已存在：{output_path}（使用 --overwrite 覆盖）")
	source = input_path.read_text(encoding="utf-8-sig")
	if file_format == "html":
		output_path.write_text(build_html(input_path.stem, source), encoding="utf-8")
	elif file_format == "json":
		output_path.write_text(build_json(input_path.stem, source), encoding="utf-8")
	else:
		build_excel(input_path.stem, source, output_path)
	return output_path


def main() -> int:
	formats = {"html", "json", "excel"}
	while True:
		file_format = input("请输入导出格式（html/json/excel，直接回车默认为 html）：").strip().lower() or "html"
		if file_format in formats:
			break
		print("格式无效，请输入 html、json 或 excel。")

	input_dir = get_app_dir().resolve()
	output_dir = input_dir
	input_files = sorted(input_dir.glob("doubao*.md"))
	if not input_files:
		print(f"未找到输入文件：{input_dir / 'doubao*.md'}")
		return 1

	converted = 0
	for input_path in input_files:
		try:
			output_path = convert_file(input_path, output_dir, file_format)
		except (OSError, UnicodeError, ValueError) as error:
			print(f"转换失败：{input_path.name}：{error}")
			continue
		print(f"已转换：{input_path.name} -> {output_path.name}")
		converted += 1
	return 0 if converted else 1


if __name__ == "__main__":
	exit_code = 1
	try:
		exit_code = main()
	except Exception as error:
		print(f"程序运行失败：{error}")
	finally:
		wait_for_exit()
	raise SystemExit(exit_code)
