from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    """
    Custom manager for User model since we use USER_EMAIL as the
    unique login identifier instead of a username.
    """

    def create_user(self, user_email, full_name, password=None, **extra_fields):
        if not user_email:
            raise ValueError("Users must have an email address")
        user = self.model(
            user_email=self.normalize_email(user_email),
            full_name=full_name,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user
# admin user created
    def create_superuser(self, user_email, full_name, password=None, **extra_fields):
        extra_fields.setdefault("role_id", User.ROLE_ADMIN)
        extra_fields.setdefault("acc_status", User.ACC_STATUS_UNLOCKED)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("user_dob","2002-02-11")
        extra_fields.setdefault("user_ssn", "000-00-0000")
        extra_fields.setdefault("user_phno", "0000000000")
        return self.create_user(user_email, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Table Name : IES_USERS
    Stores IES app user account details (Admin / Case Worker).
    """

    ROLE_ADMIN = 1
    ROLE_CW = 2
    ROLE_CHOICES = (
        (ROLE_ADMIN, "ADMIN"),
        (ROLE_CW, "CASE WORKER"),
    )

    GENDER_CHOICES = (
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    )

    ACC_STATUS_LOCKED = "LOCKED"
    ACC_STATUS_UNLOCKED = "UNLOCKED"
    ACC_STATUS_CHOICES = (
        (ACC_STATUS_LOCKED, "Locked"),
        (ACC_STATUS_UNLOCKED, "Unlocked"),
    )

    user_id = models.AutoField(primary_key=True, db_column="USER_ID")
    full_name = models.CharField(max_length=150, db_column="FULL_NAME")
    user_email = models.EmailField(unique=True, db_column="USER_EMAIL")
    user_phno = models.CharField(max_length=15, db_column="USER_PHNO")
    user_gender = models.CharField(max_length=1, choices=GENDER_CHOICES, db_column="USER_GENDER")
    user_dob = models.DateField(db_column="USER_DOB")
    user_ssn = models.CharField(max_length=11, unique=True, db_column="USER_SSN")

    active_sw = models.CharField(max_length=1, default="Y", db_column="ACTIVE_SW")
    acc_status = models.CharField(
        max_length=10,
        choices=ACC_STATUS_CHOICES,
        default=ACC_STATUS_LOCKED,
        db_column="ACC_STATUS",
    )
    role_id = models.PositiveSmallIntegerField(choices=ROLE_CHOICES, db_column="ROLE_ID")

    create_date = models.DateTimeField(auto_now_add=True, db_column="CREATE_DATE")
    update_date = models.DateTimeField(auto_now=True, db_column="UPDATE_DATE")

    created_by = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_users",
        db_column="CREATED_BY",
    )
    updated_by = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="updated_users",
        db_column="UPDATED_BY",
    )

    # Django auth plumbing
    is_active = models.BooleanField(default=True)  # framework-level active flag
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "user_email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "IES_USERS"
        verbose_name = "IES User"
        verbose_name_plural = "IES Users"

    def __str__(self):
        return f"{self.full_name} ({self.get_role_id_display()})"

    @property 
    def is_admin(self):
        return self.role_id == self.ROLE_ADMIN

    @property
    def is_case_worker(self):
        return self.role_id == self.ROLE_CW


class Plan(models.Model):
    """
    Table Name : IES_PLANS
    Stores Plans of IES app (SNAP, CCAP, Medicaid, Medicare, QHP, RIW).
    """

    PLAN_SNAP = "SNAP"
    PLAN_CCAP = "CCAP"
    PLAN_MEDICAID = "MEDICAID"
    PLAN_MEDICARE = "MEDICARE"
    PLAN_QHP = "QHP"
    PLAN_RIW = "RIW"
    PLAN_NAME_CHOICES = (
        (PLAN_SNAP, "Supplemental Nutrition Assistance Program"),
        (PLAN_CCAP, "Child Care Assistance Program"),
        (PLAN_MEDICAID, "Medicaid"),
        (PLAN_MEDICARE, "Medicare"),
        (PLAN_QHP, "Qualified Health Plan"),
        (PLAN_RIW, "Rhode Island Works"),
    )

    plan_id = models.AutoField(primary_key=True, db_column="PLAN_ID")
    plan_name = models.CharField(max_length=50, choices=PLAN_NAME_CHOICES, db_column="PLAN_NAME")
    plan_start_date = models.DateField(db_column="PLAN_START_DATE")
    plan_end_date = models.DateField(db_column="PLAN_END_DATE")
    plan_category = models.CharField(max_length=50, db_column="PLAN_CATEGORY")
    active_sw = models.CharField(max_length=1, default="Y", db_column="ACTIVE_SW")

    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="plans_created", db_column="CREATED_BY"
    )
    updated_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="plans_updated",
        db_column="UPDATED_BY",
    )
    created_date = models.DateTimeField(auto_now_add=True, db_column="CREATED_DATE")
    updated_date = models.DateTimeField(auto_now=True, db_column="UPDATED_DATE")

    class Meta:
        db_table = "IES_PLANS"
        verbose_name = "Plan"
        verbose_name_plural = "Plans"

    def __str__(self):
        return self.plan_name