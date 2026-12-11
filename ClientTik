ClientTik


TikTok Comment Analysis Tool


ClientTik is a Python-based command-line utility designed to collect and analyze publicly accessible TikTok comments.


The tool provides two main operating modes:


Features




Extract comments from individual TikTok videos.


Search for a specific user's comments across an account's videos.


Filter comments by keywords or usernames.


Sort results by likes, newest, or oldest.


Export collected data to CSV format.


Scan a specified number of account videos or attempt to scan all available videos.




Requirements




Python 3.8+


requests


yt-dlp




Installation


pip install requests yt-dlp



Usage


1. Extract video comments


python clienttik.py video "VIDEO_URL"



2. Search comments by keyword


python clienttik.py video "VIDEO_URL" -s "keyword"



3. Search for a user's comments across an account


python clienttik.py user account_name target_user --limit 30 -o results.csv



4. Export video comments


python clienttik.py video "VIDEO_URL" -o comments.csv



Limitations




Only top-level comments are collected; replies are not included.


Results depend on TikTok's public accessibility and response behavior.


TikTok may temporarily restrict automated requests.


Private or inaccessible accounts may not be supported.




Disclaimer


This project is intended for educational, research, and OSINT purposes. Users are responsible for complying with applicable laws, platform terms, and privacy requirements.


