from django.shortcuts import render

from core import settings


def frontend(request):
    if settings.DEBUG:
        return render(request, 'frontend-dev.html')
    else:
        return render(request, 'build.html')
        # path = os.path.join(os.path.dirname(__file__), 'dist', filename)
        #
        # if os.path.isfile(path):
        #     with open(path, 'rb') as file:
        #         return HttpResponse(file.read(), content_type='application/javascript')
