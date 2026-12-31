'请求头的归一、相等与增量折叠。要不要写一条新的 request/header 由这里的相等判断决定。请求头是会话日志载荷，按线协议键保持字典，这三个方法就是它的全部纯操作'
from __future__ import annotations
lazy from ....工具.值 import json值工具
lazy from ....模型后端.llm import 调用配置工具
lazy from ..事件.校验 import 允许适配器键

__all__=['请求头工具']

class 请求头工具:
    '请求头载荷的纯操作：归一、相等与纪元折叠'

    @staticmethod
    def 归一请求头(头:dict)->dict:
        '把请求头收成规范形态：空工具列表与空适配器默认字段一律省略。顶层容器另起一份，改返回值不动入参'
        结果={'config':dict(头['config'])}
        默认标记=头.get('adapterDefaults')
        if isinstance(默认标记,dict) and any(默认标记.get(键) is True for 键 in 允许适配器键):
            结果['adapterDefaults']=dict(默认标记)
        工具列表=头.get('tools')
        if 工具列表:
            结果['tools']=list(工具列表)
        return 结果

    @staticmethod
    def 请求头是否相等(甲:dict,乙:dict)->bool:
        '规范请求头的逐字段相等。工具模式按顺序比较'
        if not 调用配置工具.调用配置相等(甲['config'],乙['config']):
            return False
        甲默认=甲.get('adapterDefaults') or {}
        乙默认=乙.get('adapterDefaults') or {}
        if any(甲默认.get(键)!=乙默认.get(键) for 键 in 允许适配器键):
            return False
        甲方工具=甲.get('tools') or []
        乙方工具=乙.get('tools') or []
        if len(甲方工具)!=len(乙方工具):
            return False
        return all(json值工具.深相等json(甲项,乙项) for 甲项,乙项 in zip(甲方工具,乙方工具))

    @staticmethod
    def 折叠请求头(事件列表:list,起始:dict|None=None)->dict|None:
        '把一份日志的请求头事件收成最后一次快照之后生效的纪元请求头'
        状态=起始
        for 事件 in 事件列表:
            if 事件.类型=='request/header':
                状态=请求头工具.归一请求头(事件.数据['header'])
        return 状态
