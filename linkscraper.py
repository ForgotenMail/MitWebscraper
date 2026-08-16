import requests
import json
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from typing import cast

starting_url = "https://mitadmissions.org/blogs/"
to_visit = []
url_list = []
mitblogs = "https://mitadmissions.org/blogs/"
visited = set()
bad_urls = []

to_visit.append(starting_url)

while to_visit: 
    if to_visit[0] in visited:
        del to_visit[0]
        continue

    else:
        try:

            url = to_visit[0]

            if url.startswith(mitblogs):
                print(f"visiting {url}")
                print(f"Sites stored: {len(url_list)}")
                response = requests.get(url)
                visited.add(url)

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')

                    for link in soup.find_all('a'):
                        href = link.get("href")

                        if href is None:
                            continue

                        href = cast(str, href)

                        parsed = urlparse(href)

                        # only keep absolute URLs
                        if parsed.scheme and parsed.netloc:
                            if not parsed.fragment and not parsed.query:
                                to_visit.append(href)
                url_list.append(url)
                del to_visit[0]

        except ValueError as error:
            print(f"Error, {error} continuing")
            del to_visit[0]

        else:
            print(f"removed {url}")
            visited.add(url)
            del to_visit[0]


print(f"We found{len(url_list)} that are in the mitadmissions blog website")
print(url_list)

with open("data.json", "w") as file:
    json.dump(url_list, file, indent=4)
    
