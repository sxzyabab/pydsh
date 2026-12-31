'按已结算的 webhook 规则结果，在工作区侧创建会话'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from dataclasses import dataclass as 数据类
lazy from ...模型后端.llm import 异常工具#错误链

@数据类(frozen=True)
class 已解析请求:
    '校验过的创建参数。模型选择和智能体选项仍按内核原键交出'
    workspacePath:str
    title:str
    prompt:str
    agentPreset:str
    permissionPreset:str
    modelSelection:dict
    agentOptions:dict

class 请求字段工具:
    'webhook 会话请求里的非空字符串字段'
    @staticmethod
    def 读取必填字符串(记录:dict,字段:str)->str:
        '从规则结果读一个非空字符串字段。记录为 dict'
        if 字段 not in 记录:
            raise TypeError(f'webhook 会话请求的 {字段} 必须是非空字符串')
        字段文本=记录[字段]
        if (not isinstance(字段文本,str)) or 字段文本.strip()=='':
            raise TypeError(f'webhook 会话请求的 {字段} 必须是非空字符串')
        return 字段文本

class 回滚工具:
    'webhook 会话创建失败后的回滚日志'
    @staticmethod
    def 报告回滚失败(上下文:上下文,主题:str,错误:BaseException):
        '记录回滚失败，不替换原始失败'
        上下文.日志.警告(f'webhook：{主题} 回滚失败：{异常工具.错误链(错误)}')
