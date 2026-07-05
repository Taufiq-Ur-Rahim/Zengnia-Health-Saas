from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'appointment'
    subscription_type = 'telemedicine'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'appointment'
    subscription_type = 'telemedicine'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'appointment'
    subscription_type = 'telemedicine'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'appointment'
    subscription_type = 'telemedicine'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'appointment'
    subscription_type = 'telemedicine'
