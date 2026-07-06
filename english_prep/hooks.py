from . import __version__ as app_version

app_name = "english_prep"
app_title = "English Prep"
app_publisher = "Antigravity"
app_description = "IELTS and TOEFL Practice Platform"
app_email = "test@example.com"
app_license = "mit"

doc_events = {
    "Writing Submission": {
        "after_insert": "english_prep.english_prep.evaluator.evaluate_essay_async"
    },
    "Speaking Submission": {
        "after_insert": "english_prep.english_prep.evaluator.evaluate_speech_async"
    }
}
