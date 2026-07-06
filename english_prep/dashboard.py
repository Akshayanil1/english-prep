import frappe

@frappe.whitelist()
def get_student_dashboard_data():
    """
    Returns aggregated data for the student dashboard.
    Combines Writing Scores and Speaking Scores to estimate an overall band.
    """
    user = frappe.session.user
    
    writing_scores = frappe.get_all("Writing Submission", filters={"student": user, "status": "Evaluated"}, fields=["name", "ai_score", "creation"], order_by="creation desc")
    speaking_scores = frappe.get_all("Speaking Submission", filters={"student": user, "status": "Evaluated"}, fields=["name", "ai_score", "creation"], order_by="creation desc")
    
    avg_writing = sum([s.ai_score for s in writing_scores]) / len(writing_scores) if writing_scores else 0
    avg_speaking = sum([s.ai_score for s in speaking_scores]) / len(speaking_scores) if speaking_scores else 0
    
    # IELTS Band estimation logic (rounded to nearest 0.5)
    overall_band = (avg_writing + avg_speaking) / 2
    estimated_overall_band = round(overall_band * 2) / 2
    
    return {
        "writing_history": writing_scores,
        "speaking_history": speaking_scores,
        "averages": {
            "writing": round(avg_writing, 1),
            "speaking": round(avg_speaking, 1),
            "estimated_overall_band": estimated_overall_band
        }
    }
