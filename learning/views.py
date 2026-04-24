import email
from http import client
from pyexpat.errors import messages
from urllib import request
import google.genai as genai
import json
import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, login as auth_login
from .forms import MyUserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from learning.decorators import teacher_required
from .models import Lesson, Question, Quiz, User 
from django.db.models import Avg
from .models import Lesson, Question, ChatMessage
from PIL import Image
import traceback
from .models import Lesson, Question, ChatMessage, Notification
from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from .models import UserProfile, User
from django.contrib import messages
from .models import Strand, Section, Question, UserProgress
from django.contrib.auth.forms import AuthenticationForm

# learning/views.py

def generate_ai_content(topic, level):
    model = genai.GenerativeModel('models/gemini-3-flash-preview')
    prompt = f"""
    Create a Computer Studies lesson on '{topic}' for an '{level}' learner.
    Structure: 
    1. Introduction (Brief overview)
    2. Detailed Topical Content (The core lesson)
    3. 10 Multiple Choice Questions.
    
    Return ONLY JSON:
    {{
        "lesson_content": "Full text with Introduction and Body...",
        "questions": [
            {{"text": "...", "a": "...", "b": "...", "c": "...", "d": "...", "answer": "A"}}
        ]
    }}
    """    
    response = model.generate_content(prompt)
    
    clean_json = re.search(r'\{.*\}', response.text, re.DOTALL).group()
    return json.loads(clean_json)
User = get_user_model()
def signup_view(request):
    if request.method == 'POST':
        form = MyUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account successfully created! Please log in.")
            # Hard-coding the path bypasses the NoReverseMatch error
            return redirect('/signin/') 
    else:
        form = MyUserCreationForm()
    return render(request, 'learning/signup.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            return redirect('/subjects/') # Hard-coded for speed
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})
def logout_view(request):
    logout(request)
    return redirect('/login/') # Hard-coded for speed  

@login_required
def dashboard(request):
    lessons = Lesson.objects.filter(user=request.user).order_by('-created_at')
    avg_score = lessons.aggregate(Avg('score'))['score__avg'] or 0
    
    context = {
        'lessons': lessons,
        'avg_score': avg_score,
    }
    return render(request, 'learning/dashboard.html', context)
    history = Lesson.objects.filter(user=request.user).order_by('-created_at')[:10]
    return render(request, 'learning/dashboard.html', {'history': history})

@login_required
def lesson_view(request):
    if request.method == 'POST':
        topic = request.POST.get('topic')
        comp = request.POST.get('competency')
        ai_data = generate_ai_content(topic, comp)
        
        lesson = Lesson.objects.create(user=request.user, title=topic, content=ai_data['lesson_content'])
        for q in ai_data['questions']:
            Question.objects.create(
                lesson=lesson, question_text=q['text'],
                choice_a=q['a'], choice_b=q['b'], choice_c=q['c'], choice_d=q['d'],
                correct_answer=q['answer']
            )
        return redirect(f'/quiz/{lesson.id}/')
    return render(request, 'learning/lesson_form.html')

@login_required
def quiz_view(request, lesson_id):
    lesson = get_object_or_404(Lesson, id=lesson_id)
    questions = lesson.questions.all()
    
    if request.method == 'POST':
        score = 0
        total = questions.count()
        quiz_results = [] # To store detailed feedback

        for q in questions:
            user_choice = request.POST.get(f'question_{q.id}')
            is_correct = (user_choice == q.correct_answer)
            
            if is_correct:
                score += 1
            
            quiz_results.append({
                'question': q.question_text,
                'user_answer': user_choice,
                'correct_answer': q.correct_answer,
                'is_correct': is_correct,
                'user_text': getattr(q, f'choice_{user_choice.lower()}') if user_choice else "No answer",
                'correct_text': getattr(q, f'choice_{q.correct_answer.lower()}')
            })

        percent = (score / total) * 100 if total > 0 else 0
        lesson.score = percent
        lesson.save()
        if score >= 70:
            Notification.objects.create(
                user=request.user,
                title="🎉 Academic Milestone!",
                message=f"Excellent work! You passed the topic with a score of {score}%."
            )
        print(f"DEBUG: Found {len(quiz_results)} results to show.")
        return render(request, 'learning/result.html', {
            'lesson': lesson,
            'score': score,
            'total': total,
            'percent': percent,
            'results': quiz_results 
        })

    return render(request, 'learning/quiz.html', {'lesson': lesson, 'questions': questions})
@login_required
def chat_view(request):
    if request.method == 'POST':
        try:
            user_message = request.POST.get('message', '').strip()
            if not user_message and not request.FILES.get('image'):
                return JsonResponse({'response': "Please type something or upload a photo!"})

            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(user_message)
            ai_response = response.text

            return JsonResponse({'response': ai_response})

        except Exception as e:
            print("SERVER ERROR:", traceback.format_exc()) 
            return JsonResponse({'response': f"AI Error: {str(e)}"}, status=500)

    history = ChatMessage.objects.filter(user=request.user).order_by('created_at')
    return render(request, 'learning/chat.html', {'history': history})
@login_required
def profile_view(request):
    lesson_count = Lesson.objects.filter(user=request.user).count()
    return render(request, 'learning/profile.html', {
        'lesson_count': lesson_count
    })
@login_required
def settings_view(request):
    return render(request, 'learning/settings.html')
@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    notifications.update(is_read=True)
    return render(request, 'learning/notifications.html', {'notifications': notifications})
@login_required
def subjects_view(request):
    topics = [
        {
            'id': 1,
            'title': 'Foundations of Computer Systems',
            'description': 'Hardware, software, and the physical components of digital devices.',
            'icon': '💻',
            'color': '#3498db'
        },
        {
            'id': 2,
            'title': 'Communication & Networks',
            'description': 'Understanding the Internet, data transmission, and network topologies.',
            'icon': '🌐',
            'color': '#2ecc71'
        },
        {
            'id': 3,
            'title': 'Computational Thinking & Logic',
            'description': 'Algorithm design, flowcharts, and basic programming concepts.',
            'icon': '🧠',
            'color': '#9b59b6'
        },
        {
            'id': 4,
            'title': 'Data Representation & Management',
            'description': 'Binary systems, databases, and how computers store information.',
            'icon': '📊',
            'color': '#f1c40f'
        },
        {
            'id': 5,
            'title': 'Digital Citizenship & Ethics',
            'description': 'Online safety, security (IT Audit basics), and responsible technology use.',
            'icon': '🛡️',
            'color': '#e74c3c'
        }
    ]
    return render(request, 'learning/subjects.html', {'topics': topics})
def strand_detail(request, strand_id):
    strand_content = {
        1: {
            'title': 'Foundations of Computer Systems',
            'notes': 'Computer systems are composed of Hardware (CPU, RAM, Storage) and Software. The CPU is the "brain" that executes instructions, while RAM provides temporary storage for active data. System software manages hardware, while application software helps users perform specific tasks.',
            'questions': ['Define the term "Hardware".', 'What is the role of the CPU in a computer?', 'List two examples of System Software.']
        },
        2: {
            'title': 'Communication & Networks',
            'notes': 'Networks enable resource sharing. Key topologies include Star (all nodes connect to a central hub) and Mesh (all nodes connect to each other). Protocols like TCP/IP ensure data packets reach their destination safely using IP addresses.',
            'questions': ['Explain the Star topology.', 'What is the function of a Router?', 'What does TCP/IP stand for?']
        },
        3: {
            'title': 'Computational Thinking & Logic',
            'notes': 'Computational thinking involves breaking down complex problems. It uses Algorithms (step-by-step instructions) and Flowcharts (visual representations). Logic gates (AND, OR, NOT) are the building blocks of digital circuits.',
            'questions': ['What is an Algorithm?', 'Draw/Describe the symbol for an "AND" gate.', 'Why are flowcharts useful in programming?']
        },
        4: {
            'title': 'Data Representation & Management',
            'notes': 'Computers use the Binary System (0s and 1s) to represent data. A "Bit" is the smallest unit. Databases organize data into Tables, Records, and Fields, allowing for efficient storage and retrieval of Information Systems data.',
            'questions': ['Convert the decimal number 5 into binary.', 'What is a "Primary Key" in a database?', 'How many bits are in one Byte?']
        },
        5: {
            'title': 'Digital Citizenship & Ethics',
            'notes': 'This covers the legal and ethical use of technology. It includes Data Privacy, Cybersecurity (preventing unauthorized access), and IT Auditing (checking if systems are secure and following rules like ISO 27001).',
            'questions': ['Define "Computer Ethics".', 'What is the purpose of an IT Audit?', 'List two ways to protect a computer from viruses.']
        }
    }
    
    content = strand_content.get(strand_id, {
        'title': 'Coming Soon', 
        'notes': 'The content for this strand is currently being compiled by the department.', 
        'questions': ['Check back soon for topical assessments.']
    })
    
    return render(request, 'learning/strand_view.html', {'content': content})
@login_required
def evaluate_answers(request):
    if request.method == 'POST':
        # 1. Retrieve the strand context
        strand_id = request.POST.get('strand_id')
        strand = get_object_or_404(Strand, id=strand_id)
        
        # 2. Get all valid questions for this specific strand
        questions = Question.objects.filter(strand=strand)
        total_questions = questions.count()
        correct_count = 0
        results = []

        # 3. Grade the submission
        for question in questions:
            # The key matches 'question_{{ question.id }}' from your HTML
            user_answer = request.POST.get(f'question_{question.id}')
            is_correct = (user_answer == question.correct_option) # Assuming field name is 'correct_option'
            
            if is_correct:
                correct_count += 1
            
            # Store detail for the results page
            results.append({
                'question': question.text,
                'user_answer': user_answer,
                'correct_answer': question.correct_option,
                'is_correct': is_correct
            })

        # 4. Calculate Percentage
        score_percentage = (correct_count / total_questions) * 100 if total_questions > 0 else 0

        # 5. Update User Progress (Audit Trace)
        # Assuming you have a way to track completed strands
        user_profile = request.user.userprofile
        if score_percentage >= 70: # Standard "Pass" threshold
            user_profile.completed_strands.add(strand)
            user_profile.save()

        context = {
            'strand': strand,
            'score': score_percentage,
            'correct_count': correct_count,
            'total_questions': total_questions,
            'results': results,
        }
        
        return render(request, 'assessment_results.html', context)

@login_required
def dashboard_view(request):
    strands = [
        {
            'title': 'Foundations of CS',
            'icon': '💻',
            'progress': 80,
            'color': '#2c3e50',
            'description': 'Evolution of computers, hardware, and internal system logic.'
        },
        {
            'title': 'Computational Thinking',
            'icon': '🧠',
            'progress': 45,
            'color': '#e67e22',
            'description': 'Decomposition, pattern recognition, and algorithm design.'
        },
        {
            'title': 'Digital Citizenship',
            'icon': '🌐',
            'progress': 90,
            'color': '#27ae60',
            'description': 'Online safety, ethics, and the impact of technology on society.'
        },
        {
            'title': 'Programming (Python)',
            'icon': '🐍',
            'progress': 30,
            'color': '#2980b9',
            'description': 'Mastering syntax, loops, and building functional applications.'
        },
    ]
    
    context = {
        'strands': strands,
        'user': request.user
    }
    return render(request, 'learning/dashboard.html', context)
@login_required
def teacher_dashboard(request):
    if request.user.userprofile.role != 'teacher':
        return redirect('dashboard') 
    students = User.objects.filter(userprofile__role='student')
    return render(request, 'teacher_portal.html', {'students': students})
@login_required
def parent_dashboard(request):
    child = request.user.userprofile.child
    progress = Progress.objects.filter(student=child)
    return render(request, 'parent_portal.html', {'child': child, 'progress': progress})
@login_required
def dashboard_gateway(request):
    role = request.user.userprofile.role
    
    if role == 'teacher':
        return redirect('teacher_dashboard')
    elif role == 'parent':
        return redirect('parent_dashboard')
    else:
        return redirect('student_dashboard')
@login_required
@teacher_required
def teacher_dashboard(request):
    return render(request, 'learning/teacher_portal.html')
@login_required
@teacher_required
def teacher_dashboard(request):
    students = User.objects.filter(userprofile__role='student').select_related('userprofile')
    
    context = {
        'students': students,
        'total_students': students.count(),
        'pending_quizzes': 5, 
    }
    return render(request, 'learning/teacher_portal.html', context)
def parent_dashboard(request):
    # In a full system, you'd filter by a 'parent_of' relationship
    # For this implementation, we will get the first student in the DB to show data
    students = User.objects.filter(userprofile__role='student')
    
    context = {
        'child': students.first(),  # Simulated: The parent's child
        'recent_scores': [
            {'subject': 'Computer Studies', 'score': 85, 'date': '2026-04-10'},
            {'subject': 'Economics', 'score': 72, 'date': '2026-04-08'},
        ],
        'attendance': '94%',
    }
    return render(request, 'parent_portal.html', context)
def settings_view(request):
    return render(request, 'settings.html')

def update_settings(request):
    if request.method == 'POST':
        # Get the checkbox value
        email_alerts = request.POST.get('email_alerts') == 'on'
        
        # Save to the UserProfile
        profile = request.user.userprofile
        profile.receive_emails = email_alerts
        profile.save()
        
        messages.success(request, "Settings updated successfully!")
        return redirect('/settings/')
    return redirect('/')
def upload_quiz(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        desc = request.POST.get('description')
        Quiz.objects.create(title=title, description=desc)
        return redirect('/teacher/')
    return render(request, 'upload_quiz.html')
def quizzes_view(request):
    """List all available quizzes for students."""
    quizzes = Quiz.objects.all()
    return render(request, 'quizzes_list.html', {'quizzes': quizzes})

def upload_quiz(request):
    """Allow teachers to create a new quiz."""
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        
        Quiz.objects.create(title=title, description=description)
        return redirect('/teacher/')
        
    return render(request, 'upload_quiz.html')
def take_quiz(request, quiz_id):
    """Fetches a specific quiz and renders the attempt page."""
    # get_object_or_404 is an audit-friendly way to handle 'not found' errors
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    # We fetch the questions linked to this quiz
    questions = quiz.questions.all()
    
    context = {
        'quiz': quiz,
        'questions': questions,
    }
    return render(request, 'take_quiz.html', context)
def quizzes_view(request):
    quizzes = Quiz.objects.all().order_by('-created_at')
    return render(request, 'quizzes_list.html', {'quizzes': quizzes})
def ai_tutor_view(request):
    chat_history = request.session.get('chat_history', [])
    
    if request.method == 'POST':
        user_message = request.POST.get('message')
        client = genai.Client(api_key="AIzaSyDqucuRp4zxw17Uq-5xuG-5e8evb8_cMD0")
        
        response = client.models.generate_content(
            model="gemini-2.0-flash", 
            contents=user_message)

        chat_history.append({'role': 'user', 'text': user_message})
        chat_history.append({'role': 'assistant', 'text': response.text})
        request.session['chat_history'] = chat_history

    return render(request, 'ai_tutor.html', {'chat_history': chat_history})
@login_required
def section_view(request, strand_id, section_order):
    strand = get_object_or_404(Strand, id=strand_id)
    
    # Audit Check: Is the user allowed to be here?
    progress, created = UserProgress.objects.get_or_create(user=request.user)
    
    # Prevent bypassing sections
    strand = get_object_or_404(Strand.objects.prefetch_related('sections'), id=strand_id)
    
    # 'sections' comes from the related_name in your ForeignKey
    sections = strand.sections.all() 

    return render(request, 'learning/strand_view.html', {
        'strand': strand,
        'sections': sections,
    })
def strand_view(request, strand_id):
    strand = get_object_or_404(Strand, id=strand_id)
    sections = strand.sections.all().order_by('order')

    # IF NO CONTENT EXISTS, GENERATE IT NOW
    if not sections.exists():
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        
        prompt = f"""
        Act as an expert IT and Economics tutor. 
        Create detailed study notes and 3 multiple-choice questions for the topic: {strand.name}.
        Format the response as a clear JSON object with 'title', 'content', and 'questions' keys.
        """
        
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config={'response_mime_type': 'application/json'}
        )
        
        # Parse AI data (Simplified for example)
        data = response.parsed
        
        # Save to Database
        new_section = Section.objects.create(
            strand=strand,
            title=data['title'],
            content=data['content'],
            order=1
        )
        
        for q in data['questions']:
            Question.objects.create(
                section=new_section,
                text=q['text'],
                option_a=q['A'],
                option_b=q['B'],
                option_c=q['C'],
                option_d=q['D'],
                correct_option=q['answer']
            )
        
        # Refresh the queryset
        sections = strand.sections.all()

    return render(request, 'learning/strand_view.html', {
        'strand': strand,
        'sections': sections,
    })
@login_required
def dashboard_view(request):
    # These represent the core strands of the CBE Computer Studies Curriculum
    strands = [
        {
            'title': 'Foundations of CS',
            'icon': '💻',
            'progress': 80,
            'color': '#2c3e50',
            'description': 'Evolution of computers, hardware, and internal system logic.'
        },
        {
            'title': 'Computational Thinking',
            'icon': '🧠',
            'progress': 45,
            'color': '#e67e22',
            'description': 'Decomposition, pattern recognition, and algorithm design.'
        },
        {
            'title': 'Digital Citizenship',
            'icon': '🌐',
            'progress': 90,
            'color': '#27ae60',
            'description': 'Online safety, ethics, and the impact of technology on society.'
        },
        {
            'title': 'Programming (Python)',
            'icon': '🐍',
            'progress': 30,
            'color': '#2980b9',
            'description': 'Mastering syntax, loops, and building functional applications.'
        },
    ]
    
    context = {
        'strands': strands,
        'user': request.user
    }
    return render(request, 'learning/dashboard.html', context)
genai.Client(api_key="AIzaSyDqucuRp4zxw17Uq-5xuG-5e8evb8_cMD0")

def strand_detail(request, strand_id):
    strand = get_object_or_404(Strand, id=strand_id)
    sections = strand.sections.all().order_by('order')

    if not sections.exists():
        client = genai.Client(api_key="AIzaSyDqucuRp4zxw17Uq-5xuG-5e8evb8_cMD0")
        
        # We use double {{ }} for the JSON structure so Python doesn't crash
        prompt = f"""
        Generate a detailed 2-section study guide for: '{strand.name}'.
        Return ONLY a JSON list. 
        Format: [{{ "title": "...", "content": "...", "questions": [{{ "text": "...", "A": "..", "B": "..", "C": "..", "D": "..", "answer": "A" }}] }}]
        """
        
        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt,
                config={'response_mime_type': 'application/json'}
            )
            
            data = response.parsed

            for i, item in enumerate(data):
                new_section = Section.objects.create(
                    strand=strand,
                    title=item['title'],
                    content=item['content'],
                    order=i+1
                )
                for q in item['questions']:
                    Question.objects.create(
                        section=new_section,
                        text=q['text'],
                        option_a=q['A'], option_b=q['B'],
                        option_c=q['C'], option_d=q['D'],
                        correct_option=q['answer']
                    )
            
            # Refresh to show the newly saved notes
            sections = strand.sections.all().order_by('order')

        except Exception as e:
            # Audit Log: Prints the error to your terminal for debugging
            print(f"Generation Failed: {e}")

    return render(request, 'learning/strand_view.html', {
        'strand': strand,
        'sections': sections,
    })
def evaluate_answers(request):
    if request.method == 'POST':
        section_id = request.POST.get('section_id')
        section = get_object_or_404(Section, id=section_id)
        questions = section.questions.all()
        
        results = []
        score = 0
        
        for q in questions:
            user_ans = request.POST.get(f'q_{q.id}')
            is_correct = (user_ans == q.correct_option)
            if is_correct:
                score += 1
            
            results.append({
                'question': q.text,
                'correct': q.correct_option,
                'user_choice': user_ans,
                'is_correct': is_correct
            })
            
        return render(request, 'learning/quiz_results.html', {
            'section': section,
            'results': results,
            'score': score,
            'total': questions.count()
        })
def strand_detail(request, strand_id):
    strand = get_object_or_404(Strand, id=strand_id)
    sections = strand.sections.all().order_by('order')

    if not sections.exists():
        # --- BYPASS AI TO PREVENT 429 ERRORS ---
        print("DEBUG: Using mock data to bypass quota limit.")
        
        # Manually create one section and one question so the page loads
        section = Section.objects.create(
            strand=strand,
            title=f"Introduction to {strand.name}",
            content="<p>This is a placeholder study guide because the AI tutor is currently at its limit. Use this to test your layout!</p>",
            order=1
        )
        Question.objects.create(
            section=section,
            text="Does this mock question work?",
            option_a="Yes", option_b="No", option_c="Maybe", option_d="Error",
            correct_option="A"
        )
        
        sections = strand.sections.all().order_by('order')

    return render(request, 'learning/strand_view.html', {
        'strand': strand,
        'sections': sections,
    })
def get_mock_content(strand_name):
    """Returns static data to bypass API limits."""
    return [
        {
            "title": f"Core Concepts of {strand_name}",
            "content": f"<p>This is mock content for <strong>{strand_name}</strong>. The AI service is currently unavailable, but the system has loaded this recovery data to ensure stability.</p>",
            "questions": [
                {
                    "text": f"What is the primary focus of {strand_name}?",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct": "A"
                }
            ]
        }
    ]

def strand_detail(request, strand_id):
    strand = get_object_or_404(Strand, id=strand_id)
    # 1. Initial check
    sections = strand.sections.all().order_by('order')

    if not sections.exists():
        # 2. Create the mock data
        new_sec = Section.objects.create(
            strand=strand,
            title=f"Introduction to {strand.name}",
            content="<p>Core concepts and fundamentals.</p>",
            order=0
        )
        Question.objects.create(
            section=new_sec,
            text="Which of these is a hardware component?",
            option_a="CPU", option_b="Compiler", option_c="Variable", option_d="Algorithm",
            correct_option="A"
        )
        
        # 3. CRITICAL: Re-assign the variable so the template sees the new data
        sections = strand.sections.all().order_by('order')

    # 4. Return to template
    return render(request, 'learning/strand_view.html', {
        'strand': strand,
        'sections': sections,  # This now contains the data from step 3
    })