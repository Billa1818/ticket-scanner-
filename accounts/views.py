from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from .permissions import IsActiveAuthenticated, IsAdminRole
from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RefreshSerializer,
    ScannerCreateSerializer,
    ScannerUpdateSerializer,
    UserSerializer,
    PasswordChangeSerializer,
)
from .services import send_password_reset_email

User = get_user_model()


def get_error_code(detail):
    if not isinstance(detail, dict):
        return None
    code = detail.get('code')
    if isinstance(code, list) and code:
        return str(code[0])
    if code:
        return str(code)
    return None


def has_error_code(detail, expected_code):
    if isinstance(detail, list):
        return any(getattr(item, 'code', None) == expected_code for item in detail)
    if isinstance(detail, dict):
        return any(has_error_code(value, expected_code) for value in detail.values())
    return getattr(detail, 'code', None) == expected_code


def success_response(message, data=None, status_code=status.HTTP_200_OK):
    return Response(
        {
            'success': True,
            'message': message,
            'data': data,
        },
        status=status_code,
    )


def error_response(message, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    return Response(
        {
            'success': False,
            'message': message,
            'errors': errors or {},
        },
        status=status_code,
    )


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class LoginView(GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError as exc:
            code = get_error_code(exc.detail)
            if code == 'account_disabled':
                http_status = status.HTTP_403_FORBIDDEN
            elif 'email' in exc.detail or 'password' in exc.detail:
                http_status = status.HTTP_400_BAD_REQUEST
            else:
                http_status = status.HTTP_401_UNAUTHORIZED
            return error_response('Connexion impossible.', exc.detail, http_status)

        data = serializer.validated_data
        return success_response(
            'Connexion reussie.',
            {
                'access': data['access'],
                'refresh': data['refresh'],
                'user': UserSerializer(data['user']).data,
            },
        )


class LogoutView(GenericAPIView):
    permission_classes = [IsActiveAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Token manquant ou invalide.', serializer.errors)
        try:
            serializer.save()
        except Exception as exc:
            return error_response('Token manquant ou invalide.', {'refresh': [str(exc)]})
        return success_response('Deconnexion reussie.', None)


class RefreshView(GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = RefreshSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Token manquant.', serializer.errors)

        try:
            refresh = RefreshToken(serializer.validated_data['refresh'])
            user_id = refresh.get('user_id')
            user = User.objects.get(pk=user_id)
            if not user.is_active:
                return error_response('Compte desactive.', {'detail': 'Compte desactive.'}, status.HTTP_403_FORBIDDEN)
        except Exception:
            return error_response('Token expire ou invalide.', {'refresh': 'Token expire ou invalide.'}, status.HTTP_401_UNAUTHORIZED)

        token_serializer = TokenRefreshSerializer(data=serializer.validated_data)
        if not token_serializer.is_valid():
            return error_response('Token expire ou invalide.', token_serializer.errors, status.HTTP_401_UNAUTHORIZED)
        return success_response('Token renouvele.', token_serializer.validated_data)


class MeView(APIView):
    permission_classes = [IsActiveAuthenticated]

    def get(self, request):
        return success_response('Profil recupere.', UserSerializer(request.user).data)


class PasswordResetRequestView(GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Email manquant ou invalide.', serializer.errors)

        user = User.objects.filter(email__iexact=serializer.validated_data['email']).first()
        if user:
            send_password_reset_email(user)
        return success_response('Si ce compte existe, un email de reinitialisation a ete envoye.', None)


class PasswordResetConfirmView(GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            http_status = status.HTTP_400_BAD_REQUEST
            if has_error_code(serializer.errors, 'invalid_token'):
                http_status = status.HTTP_401_UNAUTHORIZED
            elif has_error_code(serializer.errors, 'not_found'):
                http_status = status.HTTP_404_NOT_FOUND
            return error_response('Mot de passe non modifie.', serializer.errors, http_status)
        serializer.save()
        return success_response('Mot de passe defini avec succes.', None)


class PasswordChangeView(GenericAPIView):
    permission_classes = [IsActiveAuthenticated]
    serializer_class = PasswordChangeSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return error_response('Mot de passe non modifie.', serializer.errors)
        serializer.save()
        return success_response('Mot de passe modifie avec succes.', None)


class ScannerListCreateView(GenericAPIView):
    permission_classes = [IsAdminRole]
    pagination_class = StandardPagination

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ScannerCreateSerializer
        return UserSerializer

    def get_queryset(self):
        queryset = User.objects.filter(role=User.Role.SCANNER).order_by('-date_joined')
        search = self.request.query_params.get('search')
        is_active = self.request.query_params.get('is_active')

        if search:
            queryset = queryset.filter(
                Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
            )
        if is_active is not None:
            if is_active.lower() not in ('true', 'false'):
                raise ValidationError({'is_active': 'Valeur invalide.'})
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        return queryset

    def get(self, request):
        try:
            queryset = self.get_queryset()
        except ValidationError as exc:
            return error_response('Filtre invalide.', exc.detail)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request, view=self)
        serializer = self.get_serializer(page, many=True)
        return success_response(
            'Scanners recuperes.',
            {
                'count': paginator.page.paginator.count,
                'results': serializer.data,
            },
        )

    def post(self, request):
        if User.objects.filter(email__iexact=request.data.get('email', '')).exists():
            return error_response('Email deja utilise.', {'email': ['Email deja utilise.']}, status.HTTP_409_CONFLICT)

        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return error_response('Donnees invalides.', serializer.errors)

        try:
            with transaction.atomic():
                scanner = serializer.save()
                send_password_reset_email(scanner)
        except Exception as exc:
            return error_response(
                'Erreur lors de l envoi de l email.',
                {'email': [str(exc)]},
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return success_response(
            'Scanner cree. Un email de reinitialisation a ete envoye.',
            UserSerializer(scanner).data,
            status.HTTP_201_CREATED,
        )


class ScannerDetailView(GenericAPIView):
    permission_classes = [IsAdminRole]

    def get_object(self):
        try:
            return User.objects.get(pk=self.kwargs['pk'], role=User.Role.SCANNER)
        except User.DoesNotExist:
            return None

    def get(self, request, pk):
        scanner = self.get_object()
        if scanner is None:
            return error_response('Scanner introuvable.', {'detail': 'Scanner introuvable.'}, status.HTTP_404_NOT_FOUND)
        return success_response('Scanner recupere.', UserSerializer(scanner).data)

    def patch(self, request, pk):
        scanner = self.get_object()
        if scanner is None:
            return error_response('Scanner introuvable.', {'detail': 'Scanner introuvable.'}, status.HTTP_404_NOT_FOUND)

        serializer = ScannerUpdateSerializer(scanner, data=request.data, partial=True)
        if not serializer.is_valid():
            return error_response('Donnees invalides.', serializer.errors)
        scanner = serializer.save()
        return success_response('Scanner modifie.', UserSerializer(scanner).data)


class ScannerActivateView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        scanner = User.objects.filter(pk=pk, role=User.Role.SCANNER).first()
        if scanner is None:
            return error_response('Scanner introuvable.', {'detail': 'Scanner introuvable.'}, status.HTTP_404_NOT_FOUND)
        if scanner.is_active:
            return error_response('Scanner deja actif.', {'is_active': ['Scanner deja actif.']}, status.HTTP_409_CONFLICT)
        scanner.is_active = True
        scanner.save(update_fields=['is_active'])
        return success_response('Scanner active.', {'id': scanner.id, 'is_active': scanner.is_active})


class ScannerDeactivateView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        scanner = User.objects.filter(pk=pk, role=User.Role.SCANNER).first()
        if scanner is None:
            return error_response('Scanner introuvable.', {'detail': 'Scanner introuvable.'}, status.HTTP_404_NOT_FOUND)
        if not scanner.is_active:
            return error_response('Scanner deja desactive.', {'is_active': ['Scanner deja desactive.']}, status.HTTP_409_CONFLICT)
        scanner.is_active = False
        scanner.save(update_fields=['is_active'])
        return success_response('Scanner desactive.', {'id': scanner.id, 'is_active': scanner.is_active})


class ScannerSendPasswordResetView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, pk):
        user = User.objects.filter(pk=pk).first()
        if user is None:
            return error_response('Scanner introuvable.', {'detail': 'Scanner introuvable.'}, status.HTTP_404_NOT_FOUND)
        if user.role != User.Role.SCANNER:
            return error_response(
                'Le compte n est pas un scanner.',
                {'role': ['Le compte n est pas un scanner.']},
                status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        try:
            send_password_reset_email(user)
        except Exception as exc:
            return error_response(
                'Erreur lors de l envoi de l email.',
                {'email': [str(exc)]},
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return success_response(
            'Email de reinitialisation envoye.',
            {'scanner_id': user.id, 'email': user.email},
        )
