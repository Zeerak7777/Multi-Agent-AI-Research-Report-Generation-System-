from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from tavily import TavilyClient # type: ignore
from dotenv import load_dotenv
import os
load_dotenv()

tavily = TavilyClient(api_key = os.getenv("TAVILY_API_KEY"))

#------------------------------------FIRST TOOL---------------------------------

@tool
def web_search(query : str)->str:
    """Search the web for recent and reliable information on a topic. Returns titles, URLs and Snippet"""
    results= tavily.search(query=query,max_results = 5)

    out=[]
    for i in results["results"]:
        out.append(
            f" title:{i['title']} \n 'URL':{i['url']} \n 'Snippet':{i["content"][:300]}"
        )
    return "\n-------\n".join(out)

#-------------------------------SECOND TOOL--------------------------------------------

@tool
def scrape_url(url:str)->str:
    """Scrape the URL and extract the valuable clean content for deeper reading"""
    try:
        resp= requests.get(url,timeout=8,headers={"user-agent":"Mozilla/5.0"})
        soup= BeautifulSoup(resp.text,"html.parser")
        for i in soup(["script","style","nav","footer"]):
            i.decompose()
            return soup.get_text(separator=" ",strip = True)[:3000]
    except Exception as e :
        return f"Couldnt scraoe the url{str(e)}"
print(scrape_url.invoke("https://www.aljazeera.com/news/liveblog/2026/11/18/iran-war-live-kuwait-says-intercepting-hostile-drone-attacks"))


