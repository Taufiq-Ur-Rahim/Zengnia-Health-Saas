from src.core.mixins import CustomListViewMixin, CustomDetailViewMixin, CustomCreateViewMixin, CustomUpdateViewMixin, \
    CustomDeleteViewMixin


class GenericListViewMixin(CustomListViewMixin):
    permission_prefix = 'finance'


class GenericDetailViewMixin(CustomDetailViewMixin):
    permission_prefix = 'finance'


class GenericCreateViewMixin(CustomCreateViewMixin):
    permission_prefix = 'finance'


class GenericUpdateViewMixin(CustomUpdateViewMixin):
    permission_prefix = 'finance'


class GenericDeleteViewMixin(CustomDeleteViewMixin):
    permission_prefix = 'finance'
