from __future__ import annotations

class 模型选择错误(Exception):
    '调用方没有传入页面，或当前会话选不了模型时抛出'

    @staticmethod
    def 抛出子会话不可选():
        '子智能体会话不能选择模型时抛出'
        raise 模型选择错误('已指定地址的子会话不能选择模型')
