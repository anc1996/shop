# -*- coding: utf-8 -*-
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from users.models import User
from shop.utils.jwt_auth import jwt_payload_handler, jwt_encode_handler, JSONWebTokenAuthentication
from rest_framework.test import APIRequestFactory


class UserJWTAuthTestCase(TestCase):
    databases = {'default', 'slave'}

    def setUp(self):
        self.user = User.objects.create_user(
            username='testjwtuser',
            password='Password123!',
            mobile='13800138000',
            is_staff=True
        )

    def test_jwt_encode_decode(self):
        payload = jwt_payload_handler(self.user)
        token = jwt_encode_handler(payload)
        self.assertIsInstance(token, str)

        factory = APIRequestFactory()
        request = factory.get('/users/', HTTP_AUTHORIZATION=f'JWT {token}')
        auth = JSONWebTokenAuthentication()
        user, validated_token = auth.authenticate(request)
        self.assertEqual(user.username, 'testjwtuser')

    def test_bearer_header_support(self):
        payload = jwt_payload_handler(self.user)
        token = jwt_encode_handler(payload)

        factory = APIRequestFactory()
        request = factory.get('/users/', HTTP_AUTHORIZATION=f'Bearer {token}')
        auth = JSONWebTokenAuthentication()
        user, validated_token = auth.authenticate(request)
        self.assertEqual(user.username, 'testjwtuser')

    def test_obtain_jwt_token_api(self):
        client = APIClient()
        response = client.post('/shop_admin/authorizations/', {
            'username': 'testjwtuser',
            'password': 'Password123!'
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['username'], 'testjwtuser')
        self.assertEqual(response.data['id'], self.user.id)
