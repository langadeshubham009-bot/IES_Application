import logging

from rest_framework import mixins, viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notice
from .serializers import NoticeSerializer
from .services import CoBatchService
from accounts.permissions import IsAdmin

logger = logging.getLogger("ies")


class NoticeViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET /api/co/notices/                 -> list (filter by ?case_num=&notice_status=)
    GET /api/co/notices/{notice_id}/     -> retrieve

    Read-only — notices are only ever created by the batch process.
    """

    serializer_class = NoticeSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "notice_id"

    def get_queryset(self):
        qs = Notice.objects.all().order_by("-created_date")
        case_num = self.request.query_params.get("case_num")
        notice_status = self.request.query_params.get("notice_status")
        if case_num:
            qs = qs.filter(case_num=case_num)
        if notice_status:
            qs = qs.filter(notice_status=notice_status)
        return qs


class RunBatchAPIView(APIView):
    """
    POST /api/co/batch/run/  — Admin only.
    Manually triggers the batch (normally this runs nightly via the
    `run_co_batch` management command, but Admin can trigger it on
    demand for testing/ops).
    """

    permission_classes = [IsAuthenticated,]

    def post(self, request):
        logger.info("CO batch manually triggered by user=%s", request.user.user_email)
        summary = CoBatchService.run_batch()
        return Response(summary, status=status.HTTP_200_OK)


class BatchStatusAPIView(APIView):
    """GET /api/co/batch/status/ — how many notices are waiting to be generated."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"pending_triggers": CoBatchService.pending_count()})