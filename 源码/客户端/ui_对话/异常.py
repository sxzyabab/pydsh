'对话侧的三个异常。槽位收尾工具已归 ui_渲染器.槽挂载'
from __future__ import annotations

__all__=['对话错误','不支持图片媒体类型','用户文本变换错误']


class 对话错误(Exception):
    '审批回执与槽面失败'
    def __init__(自身,消息:str,原因:object=None):
        '记下英文消息与可选结构原因'
        super().__init__(消息)
        自身.reason=原因


class 不支持图片媒体类型(Exception):
    '浏览器声明了不支持的图片类型，由 UI 边界本地化'
    def __init__(自身,媒体类型:str|None):
        '保存声明值'
        super().__init__('unsupported image media type: '+(媒体类型 or '(empty)'))
        自身.mediaType=媒体类型


class 用户文本变换错误(Exception):
    '一条用户文本规则求值失败。原文整段保留，错误交给登记的上报'
    def __init__(自身,规则标识:object,原因:object):
        '记下规则标识和原因'
        super().__init__('user-text rule "'+str(规则标识)+'" failed to evaluate')
        自身.ruleId=规则标识
        自身.__cause__=原因 if isinstance(原因,BaseException) else None
