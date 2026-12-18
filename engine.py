"""Explainable analysis: skill matching, TF-IDF, resume checklist and interview hints.
No external AI service is used. Scores are educational heuristics, not hiring decisions.
"""
from collections import Counter
import base64
import binascii
import io
import math
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'vendor'))

SKILLS = {
    'Python': ('python',), 'Java': ('java',), 'JavaScript': ('javascript','js','ecmascript'),
    'TypeScript': ('typescript',), 'C': ('c', 'c language'), 'C++': ('c++','cpp'), 'C#': ('c#','c sharp'),
    'HTML': ('html','html5'), 'CSS': ('css','css3'), 'React': ('react','react.js','reactjs'),
    'Node.js': ('node.js','nodejs','node js'), 'Express': ('express.js','expressjs','express'),
    'SQL': ('sql','structured query language'), 'MySQL': ('mysql',), 'PostgreSQL': ('postgresql','postgres'),
    'SQLite': ('sqlite',), 'MongoDB': ('mongodb','mongo db'), 'Git': ('git','github','gitlab'),
    'REST APIs': ('rest api','rest apis','restful','restful api','api development'),
    'FastAPI': ('fastapi',), 'Flask': ('flask',), 'Django': ('django',), 'Spring Boot': ('spring boot',),
    'Docker': ('docker',), 'Kubernetes': ('kubernetes','k8s'), 'Linux': ('linux','ubuntu'),
    'CI/CD': ('ci/cd','continuous integration','continuous delivery','jenkins'), 'AWS': ('aws','amazon web services'),
    'Azure': ('azure',), 'Networking': ('networking','tcp/ip','computer networks'), 'Security': ('cybersecurity','security','information security'),
    'Excel': ('excel','spreadsheets'), 'Power BI': ('power bi','powerbi'), 'Tableau': ('tableau',),
    'Pandas': ('pandas',), 'NumPy': ('numpy',), 'Statistics': ('statistics','statistical analysis','probability'),
    'Data Visualization': ('data visualization','data visualisation','matplotlib','seaborn','plotly'),
    'Machine Learning': ('machine learning','scikit-learn','sklearn'), 'Deep Learning': ('deep learning','tensorflow','pytorch'),
    'NLP': ('nlp','natural language processing'), 'Data Structures': ('data structures','algorithms','dsa'),
    'Testing': ('testing','test cases','unit tests','unit testing','software testing'),
    'Selenium': ('selenium',), 'TestNG': ('testng',), 'Agile': ('agile','scrum'),
    'Communication': ('communication','communicating','presentation skills'), 'Problem Solving': ('problem solving','problem-solving'),
    'OOP': ('oop','object-oriented','object oriented'), 'Figma': ('figma',), 'UI/UX': ('ui/ux','ux design','user experience'),
    'HTML Accessibility': ('accessibility','wcag','aria'), 'Firebase': ('firebase',), 'Scripting': ('bash','shell scripting','powershell'),
    'Data Cleaning': ('data cleaning','data preprocessing','data wrangling'), 'ETL': ('etl','extract transform load'),
}

ROLES = {
 'frontend': {'title':'Frontend Developer','description':'Build responsive web interfaces with HTML, CSS, JavaScript and React. Integrate REST APIs, use Git for version control, and ensure accessibility and testing.', 'skills':['HTML','CSS','JavaScript','React','REST APIs','Git','HTML Accessibility','Testing']},
 'fullstack': {'title':'Full Stack Developer','description':'Develop full-stack web applications using JavaScript, React, Node.js, Express, SQL or MongoDB, Git and REST APIs. Write tests and deploy reliable services.', 'skills':['JavaScript','React','Node.js','Express','SQL','MongoDB','Git','REST APIs','Testing']},
 'python': {'title':'Python Developer','description':'Build Python applications and REST APIs with FastAPI, SQL databases, Git, object-oriented programming, testing and data structures.', 'skills':['Python','FastAPI','SQL','Git','REST APIs','OOP','Testing','Data Structures']},
 'data': {'title':'Data Analyst','description':'Analyze business data using SQL, Excel, Python, Pandas, statistics, data cleaning, Power BI and data visualization. Communicate findings to stakeholders.', 'skills':['SQL','Excel','Python','Pandas','Statistics','Data Cleaning','Power BI','Data Visualization','Communication']},
 'qa': {'title':'Software Test Engineer','description':'Design test cases and automate web testing with Java, Selenium, TestNG, Git, SQL and Agile. Test REST APIs and communicate defects.', 'skills':['Testing','Java','Selenium','TestNG','Git','SQL','Agile','REST APIs','Communication']},
 'devops': {'title':'Junior DevOps Engineer','description':'Automate deployments with Git, Linux, Docker, CI/CD, Kubernetes, AWS, networking and shell scripting. Monitor service reliability.', 'skills':['Git','Linux','Docker','CI/CD','Kubernetes','AWS','Networking','Scripting']},
 'ml': {'title':'Machine Learning Intern','description':'Develop machine learning models using Python, Pandas, NumPy, statistics, data cleaning, NLP, data visualization and Git. Evaluate model performance.', 'skills':['Python','Pandas','NumPy','Statistics','Machine Learning','Data Cleaning','NLP','Data Visualization','Git']},
}

LEARNING = {
 'HTML': 'Build a semantic portfolio page with forms and tables.', 'CSS': 'Style a responsive layout using Flexbox and Grid.',
 'JavaScript': 'Build a to-do app with DOM events and async fetch.', 'React': 'Build a dashboard using components, state and routing.',
 'Node.js': 'Create a REST service with JSON endpoints.', 'Express': 'Build Express routes and middleware with validation.',
 'SQL': 'Practice joins, GROUP BY and CRUD queries in SQLite.', 'MongoDB': 'Create a collection and practice CRUD and aggregation.',
 'Git': 'Create a repository, branch, commit and merge a feature.', 'REST APIs': 'Build and test GET, POST, PUT and DELETE endpoints.',
 'Python': 'Write functions, classes and a file-processing script.', 'FastAPI': 'Create a validated API and inspect its OpenAPI docs.',
 'Data Structures': 'Implement arrays, stacks, queues and search algorithms.', 'OOP': 'Create a class hierarchy with encapsulation and polymorphism.',
 'Testing': 'Write positive, negative and boundary test cases; automate unit tests.', 'Selenium': 'Automate a login and verify an expected page title.',
 'TestNG': 'Run a parameterized test suite and generate a report.', 'Java': 'Build a Java console app using classes and exceptions.',
 'Excel': 'Clean a dataset and build pivot tables and charts.', 'Pandas': 'Clean, filter and group a CSV dataset.', 'NumPy': 'Practice arrays and vectorized calculations.',
 'Statistics': 'Practice descriptive statistics and interpreting distributions.', 'Power BI': 'Build an interactive dashboard from a CSV dataset.',
 'Data Visualization': 'Create a chart that answers a clear business question.', 'Data Cleaning': 'Handle missing values and deduplicate a real CSV.',
 'Communication': 'Practice a two-minute explanation of a project and its outcome.',
 'HTML Accessibility': 'Add keyboard navigation, labels and meaningful alt text.', 'Linux': 'Practice permissions, processes and command-line navigation.',
 'Docker': 'Containerize a small service and expose its port.', 'CI/CD': 'Create a pipeline that runs tests on a commit.',
 'Kubernetes': 'Deploy a sample service with a Deployment and Service.', 'AWS': 'Study cloud compute, storage and basic IAM concepts.',
 'Networking': 'Explain HTTP, DNS, TCP/IP and common network troubleshooting.',
 'Scripting': 'Write a shell script that backs up and validates files.', 'Agile': 'Write user stories, acceptance criteria and a sprint plan.',
 'Machine Learning': 'Train a classifier and evaluate a held-out test set.', 'NLP': 'Build a TF-IDF text classifier and explain its limitations.',
}

QUESTION_BANK = {
 'frontend': [('How would you make a webpage responsive?', ['media queries','flexbox','grid','viewport']), ('Explain how React state differs from props.', ['state','props','component','immutable']), ('How do you fetch data from an API and handle failures?', ['fetch','async','error','loading'])],
 'fullstack': [('Explain the request-response flow in a full stack application.', ['client','server','request','response','database']), ('How would you secure a login system?', ['hash','password','session','validation']), ('When would you choose SQL over a document database?', ['schema','relations','joins','transactions'])],
 'python': [('Explain the difference between a list and a tuple in Python.', ['mutable','immutable','list','tuple']), ('How would you design and validate a REST API?', ['endpoint','http','validation','status']), ('How do you handle exceptions and test a Python function?', ['try','except','assert','test'])],
 'data': [('How would you handle missing values in a dataset?', ['missing','drop','impute','median']), ('What is the difference between INNER JOIN and LEFT JOIN?', ['matching','left','rows','null']), ('How would you present insights from a dashboard?', ['visualization','trend','business','decision'])],
 'qa': [('Explain the difference between verification and validation.', ['requirements','specification','product','user']), ('How would you test a login form?', ['valid','invalid','boundary','security']), ('Why are explicit waits useful in Selenium?', ['condition','element','timeout','wait'])],
 'devops': [('Explain the difference between containers and virtual machines.', ['kernel','image','isolation','operating system']), ('What is a CI/CD pipeline?', ['build','test','deploy','automation']), ('How would you troubleshoot a failed deployment?', ['logs','health','configuration','rollback'])],
 'ml': [('What is the difference between training and test data?', ['training','test','generalization','overfitting']), ('How do you evaluate a classification model?', ['accuracy','precision','recall','f1']), ('Explain TF-IDF in text analysis.', ['term frequency','inverse document frequency','weight','document'])],
 'custom': [('How do your skills match this role?', ['skills','experience','project','result']), ('Describe a difficult technical problem you solved.', ['problem','action','solution','result']), ('How would you learn a skill needed for this role?', ['practice','project','resources','feedback'])],
}
GENERAL = [('Tell me about a project you built. What was your contribution?', ['project','role','challenge','result']), ('Describe a time you worked with a team under a deadline.', ['situation','task','action','result'])]
STOPWORDS = set('a an and are as at be been by can for from had has have how i in is it its of on or our s so that the their then they this to use using was we were will with work would you your required preferred experience skills looking candidate role job years knowledge ability strong'.split())
MAX_FILE = 5 * 1024 * 1024

def tokenize(text):
    return [w for w in re.findall(r'[a-z0-9]+(?:[+#.][a-z0-9+#.]*)?', text.lower()) if len(w)>1 and w not in STOPWORDS]

def tfidf_similarity(a,b):
    """Smoothed inverse document frequency across the two documents, cosine similarity."""
    ca, cb = Counter(tokenize(a)), Counter(tokenize(b))
    terms = ca.keys() | cb.keys()
    if not ca or not cb: return 0.0
    va, vb = [], []
    for term in terms:
        idf = math.log(3 / (1 + (term in ca) + (term in cb))) + 1
        va.append((1 + math.log(ca[term])) * idf if ca[term] else 0)
        vb.append((1 + math.log(cb[term])) * idf if cb[term] else 0)
    den = math.sqrt(sum(x*x for x in va)) * math.sqrt(sum(x*x for x in vb))
    return max(0.0, min(1.0, sum(x*y for x,y in zip(va,vb))/den)) if den else 0.0

def extract_skills(text):
    skills=[]
    for skill, aliases in SKILLS.items():
        for alias in aliases:
            # Prevent C and Java from matching C++ / C# or JavaScript.
            right = r'(?![\w+#])' if skill in ('C','C++','C#') else r'(?!\w)'
            pattern = r'(?<!\w)' + re.escape(alias) + right
            if re.search(pattern, text, re.I):
                skills.append(skill); break
    return skills

def extract_document(filename, encoded):
    if not isinstance(filename,str) or not isinstance(encoded,str): raise ValueError('Invalid file upload.')
    if len(encoded) > (MAX_FILE * 4 // 3) + 10: raise ValueError('File exceeds the 5 MB limit.')
    try: data=base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError): raise ValueError('Invalid file contents.')
    if not data: raise ValueError('The selected file is empty.')
    if len(data)>MAX_FILE: raise ValueError('File exceeds the 5 MB limit.')
    ext=Path(filename).suffix.lower()
    if ext=='.txt':
        try: text=data.decode('utf-8-sig')
        except UnicodeDecodeError: raise ValueError('Save your text file as UTF-8 and try again.')
    elif ext=='.pdf':
        try:
            from pypdf import PdfReader
            reader=PdfReader(io.BytesIO(data), strict=False)
            if reader.is_encrypted: raise ValueError('Password-protected PDFs are not supported.')
            if len(reader.pages)>30: raise ValueError('Upload a PDF with 30 pages or fewer.')
            text='\n'.join(page.extract_text() or '' for page in reader.pages)
        except ValueError: raise
        except Exception: raise ValueError('Could not read the PDF. Try a text-based PDF, DOCX or paste your resume.')
    elif ext=='.docx':
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                info=z.getinfo('word/document.xml')
                if info.file_size>5*1024*1024: raise ValueError('Document content is too large.')
                root=ET.fromstring(z.read(info))
                ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                text='\n'.join(''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in root.findall('.//w:p',ns))
        except ValueError: raise
        except Exception: raise ValueError('Could not read this DOCX file. Please try another document.')
    else: raise ValueError('Choose a PDF, DOCX or TXT file.')
    if len(text.strip())<30: raise ValueError('No readable resume text found. Scanned PDFs need OCR; paste the text instead.')
    return text[:50000]

def resume_check(text):
    email=bool(re.search(r'\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b',text,re.I))
    phone=bool(re.search(r'(?<!\d)(?:\+?\d[\d .()-]{8,}\d)(?!\d)',text))
    checks=[('Contact details',15,email and phone,'Include an email address and reachable phone number.'),
      ('Education',15,bool(re.search(r'\b(education|academic|degree|bachelor|bca|university|college)\b',text,re.I)),'Add your degree, institution and graduation year.'),
      ('Technical skills',20,len(extract_skills(text))>=3,'List at least three relevant, accurate skills.'),
      ('Projects / experience',25,bool(re.search(r'\b(projects?|experience|internship|employment)\b',text,re.I)),'Add projects or internships with your responsibilities.'),
      ('Measurable achievements',15,bool(re.search(r'\b\d+(?:\.\d+)?\s*(?:%|users?|tests?|hours?|records?|ms\b|clients?)',text,re.I)),'Quantify results where you have real evidence (e.g. tests passed).'),
      ('Readable length',10,100<=len(text.split())<=1000,'Aim for a concise, informative resume of roughly 100–1,000 words.')]
    return sum(weight for _,weight,passed,_ in checks if passed), [{'label':label,'points':weight,'passed':passed,'tip':tip} for label,weight,passed,tip in checks]

def analyze(text,role_id,custom_description='',custom_title=''):
    if not isinstance(text,str) or len(text.strip())<30: raise ValueError('Enter at least 30 characters of resume text.')
    if len(text)>50000: raise ValueError('Resume text is too long (maximum 50,000 characters).')
    if role_id=='custom':
        if not isinstance(custom_description,str) or len(custom_description.strip())<30: raise ValueError('Provide a job description of at least 30 characters.')
        if len(custom_description)>15000: raise ValueError('Job description is too long (maximum 15,000 characters).')
        title=(custom_title.strip()[:100] if isinstance(custom_title,str) else '') or 'Custom job'; description=custom_description; needed=extract_skills(description)
    elif role_id in ROLES:
        role=ROLES[role_id]; title=role['title']; description=role['description']; needed=role['skills']
    else: raise ValueError('Choose a valid target role.')
    present=extract_skills(text); matched=[s for s in needed if s in present]; missing=[s for s in needed if s not in present]
    similarity=round(tfidf_similarity(text,description)*100)
    coverage=round(100*len(matched)/len(needed)) if needed else None
    score=round(0.8*coverage+0.2*similarity) if coverage is not None else similarity
    ats,checks=resume_check(text)
    roadmap=[{'week':i//2+1,'skill':s,'task':LEARNING.get(s,f'Learn the basics of {s} and complete one practical exercise.')} for i,s in enumerate(missing)]
    return {'role_id':role_id,'role':title,'description':description,'fit':score,'coverage':coverage,'similarity':similarity,'ats':ats,'skills':present,'matched':matched,'missing':missing,'checks':checks,'roadmap':roadmap,'word_count':len(text.split()),'formula':'80% skill coverage + 20% TF-IDF text similarity' if needed else '100% TF-IDF text similarity (no catalog skills recognized)'}

def questions(role_id):
    bank=QUESTION_BANK.get(role_id, QUESTION_BANK['custom']) + GENERAL
    return [{'id':i,'question':q,'type':'Technical' if i<3 else 'Behavioral'} for i,(q,_) in enumerate(bank)]

def grade_answer(role_id,qid,answer):
    bank=QUESTION_BANK.get(role_id, QUESTION_BANK['custom'])+GENERAL
    if not isinstance(qid,int) or not 0<=qid<len(bank): raise ValueError('Invalid interview question.')
    if not isinstance(answer,str) or len(answer.strip())<10: raise ValueError('Write an answer of at least 10 characters.')
    if len(answer)>5000: raise ValueError('Answer is too long.')
    question,keywords=bank[qid]; found=[s for s in keywords if re.search(r'(?<!\w)'+re.escape(s)+r'(?!\w)',answer,re.I)]
    missing=[s for s in keywords if s not in found]
    words=len(answer.split()); score=round(80*len(found)/len(keywords)+20*min(words/40,1))
    return {'question':question,'score':score,'matched':found,'missing':missing,'suggestion':'Use a concrete example and explain the reasoning. For behavioral answers, use Situation, Task, Action, Result.' if qid>=3 else 'Explain the concept in your own words, include an example, and address the suggested concepts.','disclaimer':'Keyword-based practice feedback; it does not verify factual correctness.'}
