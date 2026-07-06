import frappe
import requests
import json

def evaluate_essay_async(doc, method):
    frappe.enqueue("english_prep.english_prep.evaluator.evaluate_essay", submission_name=doc.name, queue="default", timeout=300)

def evaluate_speech_async(doc, method):
    frappe.enqueue("english_prep.english_prep.evaluator.evaluate_speech", submission_name=doc.name, queue="default", timeout=300)

def evaluate_essay(submission_name):
    submission = frappe.get_doc("Writing Submission", submission_name)
    if submission.status == "Evaluated":
        return
        
    task = frappe.get_doc("Writing Task", submission.task)
    
    prompt = f"""
    You are an expert {task.exam_type} examiner. Grade the following essay based on the standard 4 criteria: Task Response, Coherence, Lexical Resource, and Grammar.
    Prompt: {task.prompt}
    Essay: {submission.essay_content}
    
    Return a JSON object with 'score' (float 0-9) and 'feedback' (HTML formatted string).
    """
    
    api_key = frappe.conf.get("openai_api_key")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2
    }
    
    try:
        response = requests.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
        response.raise_for_status()
        
        # Parse the response safely
        response_content = response.json()['choices'][0]['message']['content']
        # Strip markdown json blocks if present
        if response_content.startswith("```json"):
            response_content = response_content.strip("```json").strip("```").strip()
            
        result = json.loads(response_content)
        
        submission.ai_score = result.get('score', 0)
        submission.ai_feedback = result.get('feedback', 'No feedback provided.')
        submission.status = "Evaluated"
        submission.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(f"Error evaluating essay {submission_name}: {str(e)}", "Essay Evaluator")

def evaluate_speech(submission_name):
    submission = frappe.get_doc("Speaking Submission", submission_name)
    if submission.status == "Evaluated":
        return
        
    task = frappe.get_doc("Speaking Task", submission.task)
    
    if not submission.audio_recording:
        return
        
    file_doc = frappe.get_doc("File", {"file_url": submission.audio_recording})
    file_path = file_doc.get_full_path()
    
    api_key = frappe.conf.get("openai_api_key")
    headers = {"Authorization": f"Bearer {api_key}"}
    
    try:
        with open(file_path, "rb") as audio_file:
            files = {"file": audio_file}
            data = {"model": "whisper-1"}
            whisper_res = requests.post("https://api.openai.com/v1/audio/transcriptions", headers=headers, files=files, data=data)
            whisper_res.raise_for_status()
            
            transcript = whisper_res.json().get("text", "")
            submission.transcript = transcript
            
            prompt = f"Grade the following transcribed {task.exam_type} speaking response based on Fluency, Lexical Resource, Grammar, and Pronunciation. Transcript: {transcript}. Return JSON with 'score' (float) and 'feedback' (HTML string)."
            
            payload = {
                "model": "gpt-4",
                "messages": [{"role": "user", "content": prompt}],
            }
            headers["Content-Type"] = "application/json"
            
            llm_res = requests.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            llm_res.raise_for_status()
            
            response_content = llm_res.json()['choices'][0]['message']['content']
            if response_content.startswith("```json"):
                response_content = response_content.strip("```json").strip("```").strip()
                
            result = json.loads(response_content)
            
            submission.ai_score = result.get("score", 0)
            submission.ai_feedback = result.get("feedback", "")
            submission.status = "Evaluated"
            submission.save(ignore_permissions=True)
            frappe.db.commit()
    except Exception as e:
        frappe.log_error(f"Error evaluating speech {submission_name}: {str(e)}", "Speech Evaluator")
