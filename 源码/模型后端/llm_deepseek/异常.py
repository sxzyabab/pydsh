from __future__ import annotations
lazy from ..llm import 语言模型错误#Files 错误基类

__all__=('文件解析失败','深求配置错误','深求文件错误','非法上传索引错误')#仅中文公开名

class 文件解析失败(Exception):
    '上传失败，整请求可回退内联'
    def __init__(自身,原因:object=None):
        '记下原因'
        super().__init__('DeepSeek 文件接口无法解析这张请求图片')
        自身.name='FileResolutionFailure'
        if 原因 is not None:
            自身.__cause__=原因

class 深求配置错误(ValueError):
    'llm-deepseek 配置校验失败。改配置就能过'

class 深求文件错误(语言模型错误):
    'Files API 操作失败，保留 HTTP 状态供恢复政策'
    def __init__(自身,消息:str,状态:int,详情:str):
        '记下可读失败、状态与分类详情'
        if 状态==401 or 状态==403:
            错误码='AUTH'
        elif 状态==429:
            错误码='RATE_LIMIT'
        elif 状态>=500:
            错误码='SERVER'
        else:
            错误码='FILES_API'
        super().__init__(消息,错误码,{'status':状态})
        自身.name='DeepSeekFilesError'
        自身.detail=详情

class 非法上传索引错误(RuntimeError):
    '本地上传索引解不出来，这次读到的映射不可信'
