"""Export generated layouts to standalone HTML."""

from valoric_reflex.generative.models import (
    AppLayout,
    HeroBlock,
    NavBlock,
    FeatureCard,
    StatBlock,
    PricingTier,
    TestimonialBlock,
    CTABlock,
    FooterBlock,
    ChartBlock,
    TableBlock,
    MetricCard,
    FormBlock,
)


def layout_to_html(layout: AppLayout) -> str:
    """Convert an AppLayout to a complete standalone HTML document."""
    blocks_html = "\n".join(_render_block(b) for b in layout.blocks)
    title = layout.title or "Generated App"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
:root {{
  --bg: #F5F5F5; --surface: #FFFFFF; --surface-2: #EBEBEB;
  --border: #E0E0E0; --text: #141414; --text-dim: #575757;
  --text-faint: #8C8C8C; --accent: #0D82F5; --accent-light: #EDF5FF;
  --alive: #14AE5C; --danger: #E5484D; --radius: 8px;
}}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: var(--bg); color: var(--text); line-height: 1.6; }}
.container {{ max-width: 960px; margin: 0 auto; padding: 0 24px; }}
.nav {{ display: flex; justify-content: space-between; align-items: center; padding: 16px 24px; background: var(--surface); border-bottom: 1px solid var(--border); }}
.nav-brand {{ font-weight: 700; font-size: 18px; }}
.nav-links {{ display: flex; gap: 24px; }}
.nav-links a {{ color: var(--text-dim); text-decoration: none; font-size: 14px; }}
.nav-links a:hover {{ color: var(--text); }}
.hero {{ text-align: center; padding: 80px 24px; }}
.hero h1 {{ font-size: 48px; font-weight: 800; margin-bottom: 16px; }}
.hero p {{ font-size: 18px; color: var(--text-dim); max-width: 540px; margin: 0 auto 24px; }}
.btn {{ display: inline-block; padding: 10px 24px; background: var(--accent); color: #fff; border-radius: 6px; text-decoration: none; font-weight: 600; font-size: 14px; border: none; cursor: pointer; }}
.btn:hover {{ background: #0B72D6; }}
.btn-outline {{ background: var(--surface); color: var(--text); border: 1px solid var(--border); }}
.section {{ padding: 64px 24px; }}
.grid {{ display: grid; gap: 24px; }}
.grid-3 {{ grid-template-columns: repeat(3, 1fr); }}
.grid-2 {{ grid-template-columns: repeat(2, 1fr); }}
.card {{ background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 24px; }}
.card h3 {{ font-size: 16px; font-weight: 600; margin-bottom: 8px; }}
.card p {{ font-size: 14px; color: var(--text-dim); }}
.stat {{ text-align: center; padding: 16px; }}
.stat-value {{ font-size: 36px; font-weight: 700; }}
.stat-label {{ font-size: 12px; color: var(--text-faint); }}
.stat-change {{ font-size: 12px; }}
.change-up {{ color: var(--alive); }}
.change-down {{ color: var(--danger); }}
.pricing-card {{ text-align: center; }}
.pricing-card.highlighted {{ border: 2px solid var(--accent); }}
.pricing-name {{ font-size: 14px; font-weight: 600; color: var(--text-faint); }}
.pricing-price {{ font-size: 40px; font-weight: 700; margin: 8px 0; }}
.pricing-features {{ list-style: none; margin: 16px 0; }}
.pricing-features li {{ padding: 4px 0; font-size: 14px; color: var(--text-dim); }}
.testimonial {{ text-align: center; font-style: italic; }}
.testimonial-author {{ margin-top: 12px; font-weight: 600; font-style: normal; }}
.testimonial-role {{ font-size: 12px; color: var(--text-faint); font-style: normal; }}
.cta {{ text-align: center; background: var(--accent-light); border-radius: 12px; padding: 48px 24px; }}
.cta h2 {{ font-size: 28px; font-weight: 700; margin-bottom: 8px; }}
.cta p {{ color: var(--text-dim); margin-bottom: 16px; }}
.footer {{ text-align: center; padding: 32px 24px; font-size: 12px; color: var(--text-faint); border-top: 1px solid var(--border); }}
.chart-bars {{ display: flex; align-items: flex-end; gap: 16px; height: 120px; padding-top: 16px; }}
.chart-bar {{ display: flex; flex-direction: column; align-items: center; justify-content: flex-end; width: 40px; height: 100%; }}
.chart-bar-fill {{ width: 100%; background: var(--accent); border-radius: 2px 2px 0 0; }}
.chart-bar-label {{ font-size: 10px; color: var(--text-faint); margin-top: 4px; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: 12px 16px; text-align: left; border-bottom: 1px solid var(--border); font-size: 14px; }}
th {{ font-weight: 600; color: var(--text-faint); font-size: 12px; }}
.form-field {{ margin-bottom: 16px; }}
.form-field label {{ display: block; font-size: 14px; font-weight: 500; margin-bottom: 6px; }}
.form-field input, .form-field select {{ width: 100%; padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px; font-size: 14px; }}
@media (max-width: 768px) {{
  .grid-3, .grid-2 {{ grid-template-columns: 1fr; }}
  .hero h1 {{ font-size: 32px; }}
}}
</style>
</head>
<body>
{blocks_html}
</body>
</html>"""


def _render_block(block) -> str:
    """Render a single block to HTML."""
    if isinstance(block, HeroBlock):
        return f'''<section class="hero container">
<h1>{block.title}</h1>
<p>{block.subtitle}</p>
<a href="#" class="btn">{block.cta}</a>
</section>'''
    elif isinstance(block, NavBlock):
        links = "".join(f'<a href="#">{l}</a>' for l in block.links)
        return f'''<nav class="nav">
<div class="nav-brand">{block.brand}</div>
<div class="nav-links">{links}</div>
</nav>'''
    elif isinstance(block, FeatureCard):
        return f'''<div class="card">
<h3>{block.title}</h3>
<p>{block.description}</p></div>'''
    elif isinstance(block, StatBlock):
        change_class = "change-up" if block.change.startswith("+") else "change-down" if block.change.startswith("-") else ""
        change_html = f'<div class="stat-change {change_class}">{block.change}</div>' if block.change else ""
        return f'''<div class="stat">
<div class="stat-value">{block.value}</div>
<div class="stat-label">{block.label}</div>
{change_html}</div>'''
    elif isinstance(block, PricingTier):
        features = "".join(f"<li>{f}</li>" for f in block.features)
        highlighted = " highlighted" if block.highlighted else ""
        return f'''<div class="card pricing-card{highlighted}">
<div class="pricing-name">{block.name}</div>
<div class="pricing-price">{block.price}</div>
<ul class="pricing-features">{features}</ul>
<a href="#" class="btn">Choose Plan</a>
</div>'''
    elif isinstance(block, TestimonialBlock):
        return f'''<div class="card testimonial">
<p>"{block.quote}"</p>
<div class="testimonial-author">{block.author}</div>
<div class="testimonial-role">{block.role}</div>
</div>'''
    elif isinstance(block, CTABlock):
        return f'''<section class="section cta">
<h2>{block.headline}</h2>
<p>{block.subtext}</p>
<a href="#" class="btn">{block.button_text}</a>
</section>'''
    elif isinstance(block, FooterBlock):
        return f'''<footer class="footer">
<p>{block.copyright}</p></footer>'''
    elif isinstance(block, ChartBlock):
        bars = ""
        max_val = max(block.values) if block.values else 1
        for label, value in zip(block.labels, block.values):
            pct = (value / max_val) * 100 if max_val else 0
            bars += f'<div class="chart-bar"><div class="chart-bar-fill" style="height:{pct}%"></div><div class="chart-bar-label">{label}</div></div>'
        return f'''<div class="card">
<h3>{block.title}</h3>
<div class="chart-bars">{bars}</div></div>'''
    elif isinstance(block, TableBlock):
        headers = "".join(f"<th>{c}</th>" for c in block.columns)
        rows = ""
        for row in block.rows:
            cells = "".join(f"<td>{c}</td>" for c in row)
            rows += f"<tr>{cells}</tr>"
        return f'''<div class="card">
<h3>{block.title}</h3>
<table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table></div>'''
    elif isinstance(block, MetricCard):
        trend_icon = "📈" if block.trend == "up" else "📉" if block.trend == "down" else ""
        delta_html = f'<span>{trend_icon} {block.delta}</span>' if block.delta else ""
        return f'''<div class="card">
<div style="font-size:12px;color:var(--text-faint)">{block.label}</div>
<div style="font-size:28px;font-weight:700">{block.value}</div>
{delta_html}</div>'''
    elif isinstance(block, FormBlock):
        fields = ""
        for f in block.fields:
            if isinstance(f, dict):
                label = f.get("label", "")
                placeholder = f.get("placeholder", "")
                field_type = f.get("field_type", "text")
                if field_type == "select" and f.get("options"):
                    options = "".join(f"<option>{o}</option>" for o in f["options"])
                    fields += f'<div class="form-field"><label>{label}</label><select>{options}</select></div>'
                else:
                    fields += f'<div class="form-field"><label>{label}</label><input type="{field_type}" placeholder="{placeholder}"></div>'
            else:
                fields += f'<div class="form-field"><label>{f.label}</label><input type="{f.field_type}" placeholder="{f.placeholder}"></div>'
        return f'''<div class="card">
<h3>{block.title}</h3>
<form>{fields}<button type="submit" class="btn">{block.submit_label}</button></form></div>'''
    return ""
