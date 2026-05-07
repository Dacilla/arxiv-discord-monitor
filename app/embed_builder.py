from app.models import Paper


def build_embed(paper: Paper) -> dict:
    """
    Build a Discord webhook embed from a Paper.

    Returns a dict suitable for the "embeds" key of a webhook payload.
    """
    abstract_excerpt = paper.summary or ""
    if len(abstract_excerpt) > 300:
        abstract_excerpt = abstract_excerpt[:297] + "..."

    fields = []
    if paper.authors:
        fields.append({
            "name": "Authors",
            "value": paper.authors,
            "inline": False,
        })

    if paper.primary_category:
        cat_value = paper.primary_category
        if paper.categories and paper.categories != paper.primary_category:
            cat_value = f"{paper.primary_category} ({paper.categories})"
        fields.append({
            "name": "Category",
            "value": cat_value,
            "inline": True,
        })

    fields.append({
        "name": "arXiv",
        "value": paper.base_id,
        "inline": True,
    })

    if paper.published_at:
        fields.append({
            "name": "Submitted",
            "value": paper.published_at,
            "inline": True,
        })

    embed = {
        "title": paper.title,
        "url": paper.abstract_url or f"https://arxiv.org/abs/{paper.base_id}",
        "description": abstract_excerpt,
        "color": 0x2ECC71,
        "fields": fields,
        "footer": {
            "text": "arXiv paper monitor",
        },
    }

    if paper.published_at:
        embed["timestamp"] = f"{paper.published_at}T00:00:00Z"

    return embed
