from django.shortcuts import render

# Create your views here.
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, Plan
from .serializers import (
    UserCreateSerializer,
    UserSerializer,
    LoginSerializer,
    PlanSerializer,
)
from .services import AccountService, PlanService, UserAuthService
from .permissions import IsAdmin,IsCaseWorker


class AccountViewSet(viewsets.ModelViewSet):
    """
    Handles: Create / Update / Delete(deactivate) / Retrieve / List
    for Case Worker & Admin accounts.

    Maps to your Java AccountRestController.java
    """

    queryset = User.objects.filter(active_sw="Y").order_by("-create_date")
    permission_classes = [IsAuthenticated, IsAdmin]  # only Admin manages accounts

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def perform_create(self, serializer):
        # created_by comes from the logged-in admin, never from client input90
        AccountService.create_account(serializer.validated_data, created_by_user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        # Soft delete instead of DB row deletion
        user = self.get_object()
        AccountService.deactivate_account(user.user_id, updated_by_user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def unlock(self, request, pk=None):
        """POST /api/accounts/users/{id}/unlock/"""
        user = AccountService.unlock_account(pk, updated_by_user=request.user)
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=["post"])
    def lock(self, request, pk=None):
        """POST /api/accounts/users/{id}/lock/"""
        user = AccountService.lock_account(pk, updated_by_user=request.user)
        return Response(UserSerializer(user).data)


class PlanViewSet(viewsets.ModelViewSet):
    """
    Handles Plan CRUD. Maps to your Java PlanRestController.java
    """

    queryset = Plan.objects.filter(active_sw="Y").order_by("-created_date")
    serializer_class = PlanSerializer
    permission_classes= [IsAuthenticated]

   

# login user
class LoginAPIView(APIView):
    """
    POST /api/accounts/login/
    Maps to your Java UserRestController.java login() method.
    """

    permission_classes = [AllowAny]  # must be reachable without a token

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = UserAuthService.login(
            serializer.validated_data["user_email"],
            serializer.validated_data["password"],
        )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            }
        )


class DashboardAPIView(APIView):
    """
    GET /api/accounts/dashboard/
    Returns summary cards for the logged-in case worker/admin.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Deliberately kept simple here — real counts (applications,
        # approved/denied) get wired in once the AR/ED apps exist.
        return Response(
            {
                "user": UserSerializer(request.user).data,
                "role": request.user.get_role_id_display(),
            }
        )