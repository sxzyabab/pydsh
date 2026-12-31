'官方 DeepSeek 请求的顶层扩展字段注册表。提供方按字段准备一份值，接纳是请求被接受后要跑的回调'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from copy import deepcopy as 深复制
lazy from json import dumps as 编码json
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 聚合错误
lazy from .异常 import 扩展错误
lazy from ..llm_deepseek import 扩展准备结果
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['扩展错误','官方请求扩展注册表']

class 官方请求扩展注册表(服务):
    '每个顶层字段只允许一个提供方'
    def __init__(自身,上下文:上下文):
        '以 deepseekLlmApiExtensions 名安装'
        super().__init__(上下文,'deepseekLlmApiExtensions')
        自身.提供方表={}
        自身.警告过的字段=set()

    def 注册字段(自身,字段:object,提供方:object)->object:
        '副作用寿命内独占字段，重复则拒绝'
        字段名=str(字段)
        if 字段名=='' or 字段名.strip()!=字段名:
            raise 扩展错误('字段名必须是去掉首尾空白的非空字符串')
        def 占用字段()->可调用:
            '占字段，拆除时释放'
            if 字段名 in 自身.提供方表:
                raise 扩展错误(f'字段 {编码json(字段名,ensure_ascii=False)} 已经注册')
            自身.提供方表[字段名]=提供方
            def 释放字段():
                '释放字段'
                自身.提供方表.pop(字段名,None)
            return 释放字段
        标签='deepseekLlmApiExtensions.register('+编码json(字段名,ensure_ascii=False)+')'
        return 自身.ctx.副作用(占用字段,标签)

    def 准备(自身,请求:dict)->扩展准备结果:
        '准备失败的字段省略。请求为 dict'
        准备结果=[]
        for 字段,提供方 in list(自身.提供方表.items()):
            try:
                结果=提供方.准备(请求)
                if 结果 is None:
                    准备结果.append(None)
                else:
                    #拆掉提供方手里的可变别名，发出去的是另一份
                    准备结果.append((字段,深复制(结果['value']),结果))
            except Exception as 错误:
                if 字段 not in 自身.警告过的字段:
                    自身.警告过的字段.add(字段)
                    自身.ctx.日志.警告(
                        f'本请求省略字段 {编码json(字段,ensure_ascii=False)}，准备失败：{错误}',
                    )
                准备结果.append(None)
        字段表={}
        回调列表=[]
        for 准备项 in 准备结果:
            if 准备项 is None:
                continue
            字段名,字段值,原始结果=准备项
            字段表[字段名]=字段值
            if 'accept' in 原始结果 and 原始结果['accept'] is not None:
                回调列表.append(原始结果['accept'])
        已跑=False
        记下的错误=None
        def 接纳字段():
            '回调全部跑完再报告；再次调用复用第一次的结果'
            nonlocal 已跑,记下的错误
            if 已跑:
                if 记下的错误 is not None:
                    raise 记下的错误
                return None
            已跑=True
            错误列表=[]
            for 回调 in 回调列表:
                try:
                    回调()
                except Exception as 错误:
                    错误列表.append(错误)
            if len(错误列表)==1:
                记下的错误=错误列表[0]
                raise 记下的错误
            if len(错误列表)>1:
                记下的错误=聚合错误(错误列表,'DeepSeek 请求扩展接纳失败')
                raise 记下的错误
            return None
        return 扩展准备结果(字段表,接纳字段)

default=官方请求扩展注册表
