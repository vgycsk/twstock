# -*- coding: utf-8 -*-


class ServiceError(Exception):
    pass


class InvalidDaysError(ServiceError):
    pass


class StockNotFoundError(ServiceError):
    pass


class NoDataError(ServiceError):
    pass


class UpstreamError(ServiceError):
    pass
