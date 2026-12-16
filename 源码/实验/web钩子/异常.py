__all__=['网络钩子错误','会话错误']

class 网络钩子错误(Exception):
    '本包异常基类'

class 会话错误(网络钩子错误):
    'webhook 会话创建路径上的失败'
