'跨边界 JSON 克隆与普通容器判定'
from __future__ import annotations
lazy from ...基础设施.通用工具 import 是否有限数
lazy from .异常 import 宿主运行器错误

__all__=[
    '模式类型','合法类型文','注解键','返回预览上限',
    'json门面工具',
]

模式类型=frozenset(('string','number','integer','boolean','null','object','array','json'))
合法类型文="'string' | 'number' | 'integer' | 'boolean' | 'null' | 'object' | 'array' | 'json'"
注解键=('description','title','default','examples')
返回预览上限=120

class json门面工具:
    '跨边界 JSON 克隆、普通容器判定与模式键检查'

    @staticmethod
    def 是否普通记录(记录:object)->bool:
        '普通字典，拒绝子类与数组'
        return type(记录) is dict

    @staticmethod
    def 是否稠密普通数组(数组:object)->bool:
        '普通列表且无额外自有属性'
        if type(数组) is not list:
            return False
        额外=getattr(数组,'__dict__',None)
        if 额外 is not None and len(额外)>0:
            return False
        return True

    @staticmethod
    def 断言模式容器键(模式记录:dict,路径:str):
        '模式记录只能有字符串键'
        for 字段名 in 模式记录:
            if not isinstance(字段名,str):
                raise 宿主运行器错误(f'harness.defineTool {路径} 只能包含自有可枚举的字符串键')

    @staticmethod
    def 克隆json(原json:object,路径:str)->object:
        '跨边界无损 JSON 克隆；path 带调用方错误前缀'
        祖先=set()
        分离根=None
        def 写入(去向:dict,装入项:object):
            '把一项装到根、数组下标或对象键'
            nonlocal 分离根
            种=去向['kind']
            if 种=='root':
                分离根=装入项
                return
            if 种=='array':
                去向['target'][去向['index']]=装入项
                return
            去向['target'][去向['key']]=装入项
        def 拒绝(处:str):
            '教学拒绝非 JSON'
            raise 宿主运行器错误(
                f'{处} 必须是无损 JSON 数据（对象、数组、字符串、数字、布尔、null）——'
                '不能是类实例、函数、Map/Set、Date 或 undefined。请用需要的值构造普通对象，'
                '调用方不需要返回值时 `return null`。'
            )
        任务列表=[{'kind':'visit','value':原json,'path':路径,'destination':{'kind':'root'}}]
        任务=任务列表.pop() if 任务列表 else None
        while 任务 is not None:
            #离开节点时从祖先集拿掉
            if 任务['kind']=='leave':
                祖先.discard(id(任务['source']))
                任务=任务列表.pop() if 任务列表 else None
                continue
            #数组项单独成任务，下标越界按非 JSON 拒绝
            if 任务['kind']=='array-item':
                源=任务['source']
                下标=任务['index']
                if 下标>=len(源):
                    拒绝(任务['path'])
                任务列表.append({
                    'kind':'visit',
                    'value':源[下标],
                    'path':f"{任务['path']}[{下标}]",
                    'destination':{'kind':'array','target':任务['target'],'index':下标},
                })
                任务=任务列表.pop() if 任务列表 else None
                continue
            当前=任务['value']
            if 当前 is None or isinstance(当前,str) or isinstance(当前,bool):
                写入(任务['destination'],当前)
                任务=任务列表.pop() if 任务列表 else None
                continue
            if isinstance(当前,(int,float)) and not isinstance(当前,bool):
                if not 是否有限数(当前):
                    拒绝(任务['path'])
                写入(任务['destination'],当前)
                任务=任务列表.pop() if 任务列表 else None
                continue
            #环，或不是普通 dict/list，按非 JSON 拒绝
            if not isinstance(当前,(dict,list)) or id(当前) in 祖先:
                拒绝(任务['path'])
            #数组倒序入栈，弹栈后仍是原顺序
            if isinstance(当前,list):
                if not json门面工具.是否稠密普通数组(当前):
                    拒绝(任务['path'])
                输出=[]
                写入(任务['destination'],输出)
                祖先.add(id(当前))
                任务列表.append({'kind':'leave','source':当前})
                下标=len(当前)-1
                while 下标>=0:
                    任务列表.append({
                        'kind':'array-item',
                        'source':当前,
                        'index':下标,
                        'path':任务['path'],
                        'target':输出,
                    })
                    下标-=1
                任务=任务列表.pop() if 任务列表 else None
                continue
            if not json门面工具.是否普通记录(当前):
                拒绝(任务['path'])
            for 字段名 in 当前:
                if not isinstance(字段名,str):
                    拒绝(任务['path'])
            #对象字段同样倒序入栈
            输出={}
            写入(任务['destination'],输出)
            祖先.add(id(当前))
            任务列表.append({'kind':'leave','source':当前})
            条目=list(当前.items())
            下标=len(条目)-1
            while 下标>=0:
                键,子值=条目[下标]
                任务列表.append({
                    'kind':'visit',
                    'value':子值,
                    'path':f"{任务['path']}.{键}",
                    'destination':{'kind':'object','target':输出,'key':键},
                })
                下标-=1
            任务=任务列表.pop() if 任务列表 else None
        return 分离根

    @staticmethod
    def 复制注解(模式记录:dict,输出:dict,路径:str):
        '复制共享注解词'
        if 'description' in 模式记录:
            输出['description']=模式记录['description']
        if 'title' in 模式记录:
            输出['title']=模式记录['title']
        if 'default' in 模式记录:
            输出['default']=json门面工具.克隆json(模式记录['default'],f'harness.defineTool {路径}.default')
        if 'examples' in 模式记录:
            输出['examples']=json门面工具.克隆json(模式记录['examples'],f'harness.defineTool {路径}.examples')

    @staticmethod
    def 断言模式键(模式记录:dict,路径:str,允许:tuple):
        '拒绝统一 DSL 会忽略的键'
        json门面工具.断言模式容器键(模式记录,路径)
        for 字段名 in 模式记录:
            if 字段名 not in 允许:
                raise 宿主运行器错误(f'harness.defineTool {路径}.{字段名} 不被统一 schema DSL 支持')

