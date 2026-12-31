from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..cordis服务端 import 宿主巡检提供方登记
lazy from .名录 import 事件目录
lazy from .异常 import 巡检错误

__all__=[
    '巡检输入工具','巡检登记工具',
    '空输入','任意输出','服务输入','事件输入','服务输出','事件输出',
    '配置输入','配置输出','宿主事件',
]

class 巡检输入工具:
    '巡检查询的精确名字段构造与读取'

    @staticmethod
    def 精确输入(字段:str,说明:str)->dict:
        '构造可选精确名字段'
        return {'type':'object','properties':{字段:{'type':'string','description':说明}},'additionalProperties':False}

    @staticmethod
    def 读精确(输入:object,字段:str)->str|None:
        '读取精确名字段'
        if not isinstance(输入,dict):
            return None
        值=输入[字段] if 字段 in 输入 else None
        return 值 if isinstance(值,str) else None

空输入={'type':'object','properties':{},'additionalProperties':False}
任意输出={'description':'本巡检提供方拥有的 JSON 数据。'}
服务输入=巡检输入工具.精确输入('service','精确 Service 键。省略则返回压缩的服务与方法签名目录。')
事件输入=巡检输入工具.精确输入('event','精确 Event 名。省略则返回压缩的事件与监听签名目录。')
服务输出={'description':'压缩服务目录，或一份精确服务契约（只含其引用到的类型声明）。'}
事件输出={'description':'压缩事件目录，或一份精确事件契约（只含其引用到的类型声明）。'}
配置输入={
    'type':'object',
    'properties':{
        'entry':{'type':'string','description':'目录中的精确 Loader 条目 id；返回该条目投影后的 Config 模式。'},
        'name':{'type':'string','description':'精确插件包名；把目录限制到它的条目。'},
        'offset':{'type':'number','description':'从 0 起的目录偏移；默认 0。'},
        'limit':{'type':'number','description':'目录页大小，1 到 100；默认 25。'},
    },
    'additionalProperties':False,
}
配置输出={'description':'一页现场条目（含 patch id、Config 状态、total 与 nextOffset），或一条目投影后的 JSON Schema（含共享定义、省略接受与投影限制）。'}
宿主事件=[事件 for 事件 in 事件目录 if not 事件['name'].startswith('cordis/')]

class 巡检登记工具:
    '组装只有一个查询方法的静态目录提供方'

    @staticmethod
    def 组装登记(标识:str,说明:str,方法:str,查询实现:可调用,输入模式:dict|None=None,输出模式:dict|None=None)->宿主巡检提供方登记:
        '组装只有一个查询方法的静态目录提供方'
        if 输入模式 is None:
            输入模式=空输入
        if 输出模式 is None:
            输出模式=任意输出
        def 查询(请求方法:str,输入:object=None,查询上下文:object=None)->object:
            '委托给目录查询'
            if 请求方法!=方法:
                raise 巡检错误('未知 '+标识+' 巡检方法 "'+请求方法+'"')
            return 查询实现(输入)
        return 宿主巡检提供方登记({
            'id':标识,
            'description':说明,
            'methods':[{
                'name':方法,
                'description':说明,
                'inputSchema':输入模式,
                'outputSchema':输出模式,
            }],
        },查询)
