"""Report generator: produces HTML and JSON reports from TestReport."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from core.models import TestReport

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang=\"zh-CN\">
<head>
<meta charset=\"UTF-8\">
<title>{{ project_name }} - CAN 测试报告</title>
<style>
body { font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; background: #f5f6fa; }
.container { max-width: 960px; margin: 0 auto; background: #fff; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
h1 { color: #2c3e50; }
.summary { display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin: 20px 0; }
.card { background: #ecf0f1; padding: 15px; border-radius: 6px; text-align: center; }
.card.pass { background: #d4edda; }
.card.fail { background: #f8d7da; }
.card.warn { background: #fff3cd; }
table { width: 100%; border-collapse: collapse; margin-top: 20px; }
th, td { padding: 10px; border-bottom: 1px solid #ddd; text-align: left; }
th { background: #34495e; color: #fff; }
tr:hover { background: #f1f1f1; }
.status-pass { color: #27ae60; font-weight: bold; }
.status-fail { color: #e74c3c; font-weight: bold; }
.status-error { color: #e67e22; font-weight: bold; }
</style>
</head>
<body>
<div class=\"container\">
<h1>{{ project_name }} - CAN 信号自动化测试报告</h1>
<p>生成时间: {{ created_at }}</p>
<div class=\"summary\">
  <div class=\"card\"><h3>总用例</h3><p>{{ total_cases }}</p></div>
  <div class=\"card pass\"><h3>通过</h3><p>{{ passed }}</p></div>
  <div class=\"card fail\"><h3>失败</h3><p>{{ failed }}</p></div>
  <div class=\"card warn\"><h3>覆盖率</h3><p>{{ coverage_percent }}%</p></div>
</div>
<h2>执行摘要</h2>
<pre>{{ summary }}</pre>
<h2>详细结果</h2>
<table>
<tr><th>用例ID</th><th>状态</th><th>实际值</th><th>预期值</th><th>偏差</th><th>日志</th></tr>
{% for r in results %}
<tr>
  <td>{{ r.test_case_id }}</td>
  <td class=\"status-{{ r.status }}\">{{ r.status }}</td>
  <td>{{ r.actual_value }}</td>
  <td>{{ r.expected_value }}</td>
  <td>{{ r.deviation }}</td>
  <td>{{ r.logs | join(', ') }}</td>
</tr>
{% endfor %}
</table>
</div>
</body>
</html>
"""


def generate_json(report: TestReport, output_dir: str) -> str:
    """Generate JSON report file."""
    path = Path(output_dir) / "report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report.model_dump(), f, ensure_ascii=False, indent=2, default=str)
    return str(path)


def generate_html(report: TestReport, output_dir: str) -> str:
    """Generate HTML report file."""
    try:
        from jinja2 import Template
    except ImportError:
        # Fallback without jinja2
        return _generate_html_fallback(report, output_dir)

    path = Path(output_dir) / "report.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmpl = Template(HTML_TEMPLATE)
    html = tmpl.render(report.model_dump())
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return str(path)


def _generate_html_fallback(report: TestReport, output_dir: str) -> str:
    path = Path(output_dir) / "report.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "<html><head><meta charset='UTF-8'><title>CAN Report</title></head><body>",
        f"<h1>{report.project_name}</h1>",
        f"<p>Total: {report.total_cases}, Passed: {report.passed}, Failed: {report.failed}, Coverage: {report.coverage_percent}%</p>",
        "<pre>" + report.summary + "</pre>",
        "</body></html>",
    ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return str(path)


def generate_all(report: TestReport, output_dir: str) -> dict[str, str]:
    """Generate both JSON and HTML reports."""
    return {
        "json": generate_json(report, output_dir),
        "html": generate_html(report, output_dir),
    }
