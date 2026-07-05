from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'ehr'
    subscription_type = 'telemedicine'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'ehr'
    subscription_type = 'telemedicine'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'ehr'
    subscription_type = 'telemedicine'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'ehr'
    subscription_type = 'telemedicine'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'ehr'
    subscription_type = 'telemedicine'
