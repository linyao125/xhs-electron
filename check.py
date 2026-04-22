import os 
files = ["backend/api/analysis.py", "backend/ai/prompts.py"] 
for f in files: 
    print(f, open(f,"rb").read().count(b"\x00")) 
