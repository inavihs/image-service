from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from . import storage


def index(request):
    return render(request, 'index.html')


class ImagesView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file = request.FILES.get('image')
        username = request.data.get('username', '').strip()
        image_description = request.data.get('image_description', '')

        if not file or not username:
            return Response({'error': 'image and username are required'}, status=400)

        item = storage.upload_image(file, file.name, username, image_description)
        return Response(item, status=201)

    def get(self, request):
        filters = {}
        if request.query_params.get('username'):
            filters['username'] = request.query_params.get('username')
        if request.query_params.get('uploaded_after'):
            filters['uploaded_after'] = request.query_params.get('uploaded_after')

        images = storage.list_images(**filters)
        return Response(images)


class ImageDetailView(APIView):

    def get(self, request, image_id):
        item, url = storage.get_image(image_id)
        if not item:
            return Response({'error': 'not found'}, status=404)
        return Response({**item, 'url': url})

    def delete(self, request, image_id):
        deleted = storage.delete_image(image_id)
        if not deleted:
            return Response({'error': 'not found'}, status=404)
        return Response(status=204)
