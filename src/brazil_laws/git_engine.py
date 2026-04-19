import os
import shutil
import asyncio
import json
from git import Repo
from datetime import datetime
from brazil_laws.ingestion import fetch_law_at_date
from brazil_laws.processor import convert_html_to_markdown

def commit_at_date(repo, date_obj, message):
    """
    Helper to create a commit with a specific historical date.
    """
    date_iso = date_obj.strftime("%Y-%m-%dT12:00:00")
    os.environ["GIT_AUTHOR_DATE"] = date_iso
    os.environ["GIT_COMMITTER_DATE"] = date_iso
    repo.index.commit(message)

async def run_law_pipeline(urn, initial_date, initial_msg, amendments_json, repo_name, file_name="TEXT.md", limit=None):
    """
    Runs the pipeline to create a Git history for a specific law.
    """
    output_dir = repo_name
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir)
    
    repo = Repo.init(output_dir)
    
    with open(amendments_json, "r", encoding="utf-8") as f:
        list_amendments = json.load(f)
    
    if limit:
        list_amendments = list_amendments[:limit]

    # 1. Process Original version
    print(f"--- Processing Original for {repo_name} (Date: {initial_date.date()}) ---")
    html = await fetch_law_at_date(urn, initial_date)
    markdown = convert_html_to_markdown(html)
    
    file_path = os.path.join(output_dir, file_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(markdown)
        
    repo.index.add([file_name])
    commit_at_date(repo, initial_date, initial_msg)
    
    # 2. Process each amendment
    for am in list_amendments:
        date_str = am['date']
        date = datetime.strptime(date_str, "%Y-%m-%d")
        label = am.get('number', am.get('title', 'Reforma'))
        
        print(f"--- Processing {label} (Date: {date.date()}) [{list_amendments.index(am)+1}/{len(list_amendments)}] ---")
        
        try:
            html = await fetch_law_at_date(urn, date) 
            markdown = convert_html_to_markdown(html)
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(markdown)
                
            repo.index.add([file_name])
            commit_at_date(repo, date, f"Reforma: {label}")
        except Exception as e:
            print(f"Error processing {label}: {e}")
            continue
            
    # Cleanup env vars
    os.environ.pop("GIT_AUTHOR_DATE", None)
    os.environ.pop("GIT_COMMITTER_DATE", None)
        
    print(f"\nPipeline for {repo_name} Complete!")

async def main():
    # Run Constitution
    print("Starting Constitution Pipeline (Full)...")
    const_initial_date = datetime(1988, 10, 5)
    await run_law_pipeline(
        urn="urn:lex:br:federal:constituicao:1988-10-05;1988",
        initial_date=const_initial_date,
        initial_msg="Promulgação da Constituição de 1988",
        amendments_json="data/constitution_amendments.json",
        repo_name="brazil-constitution-repo",
        file_name="CONSTITUICAO.md"
    )

    # Run Civil Code
    print("\nStarting Civil Code Pipeline (Full)...")
    cc_initial_date = datetime(2002, 1, 10)
    await run_law_pipeline(
        urn="urn:lex:br:federal:lei:2002-01-10;10406",
        initial_date=cc_initial_date,
        initial_msg="Publicação do Código Civil (Lei 10.406)",
        amendments_json="data/civil_code_amendments.json",
        repo_name="brazil-civil-code-repo",
        file_name="CODIGO_CIVIL.md"
    )


if __name__ == "__main__":
    asyncio.run(main())
