"""Command-line entry point for the finance news pipeline."""

from src.pipeline import run_pipeline


if __name__ == "__main__":
    articles_df = run_pipeline()
    print("Finance news pipeline executed successfully.")
    print(f"Final articles: {len(articles_df)}")
    export_paths = articles_df.attrs.get("export_paths", {})
    if export_paths:
        if export_paths.get("csv"):
            print(f"CSV exported to: {export_paths['csv']}")
        if export_paths.get("json"):
            print(f"JSON exported to: {export_paths['json']}")
        if export_paths.get("html"):
            print(f"HTML exported to: {export_paths['html']}")

    if not articles_df.empty:
        risk_count = int(articles_df["risk_flag"].sum()) if "risk_flag" in articles_df else 0
        print(f"Risk flagged articles: {risk_count}")

        if "alpha_score" in articles_df:
            print(f"Alpha score average: {articles_df['alpha_score'].mean():.2f}")
            print(f"Alpha score min: {articles_df['alpha_score'].min():.2f}")
            print(f"Alpha score max: {articles_df['alpha_score'].max():.2f}")

        if "category" in articles_df:
            print("\nCategory distribution:")
            for category, count in articles_df["category"].value_counts().items():
                print(f"{category}: {count}")

        preview_columns = [
            "title",
            "source",
            "category",
            "summary",
            "sentiment_label",
            "sentiment_score",
            "alpha_score",
            "risk_flag",
            "risk_reason",
            "url",
        ]
        print()
        print(articles_df[preview_columns].head().to_string(index=False))
