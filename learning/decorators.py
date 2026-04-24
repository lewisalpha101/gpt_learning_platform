from django.shortcuts import redirect
from functools import wraps

def teacher_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        # 1. Check if user is logged in
        if not request.user.is_authenticated:
            return redirect('login')
        
        # 2. Check the UserProfile role
        # We use getattr to safely handle cases where a profile might not exist
        profile = getattr(request.user, 'userprofile', None)
        if profile and profile.role == 'teacher':
            return view_func(request, *args, **kwargs)
        
        # 3. If not a teacher, kick them back to the student dashboard
        return redirect('dashboard')
        
    return _wrapped_view