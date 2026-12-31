'凭证 YAML 文档的解析与渲染'
from __future__ import annotations
lazy import os,copy
lazy from dataclasses import dataclass as 数据类
lazy import yaml#只在解析与渲染凭证文档时用
lazy from ..凭据 import 凭证工具,接口密钥记录,授权记录,环境项
lazy from .异常 import 本地凭据错误

凭证文件名='.credentials.yaml'#harness 主目录内凭证文档的基名
文档版本=1#本构建读写的布局版本

@数据类(frozen=True)
class 凭证文档:
    '解析后的凭证文档。陌生键是本版本不认识的顶层键名，只报告不解析'
    引用表:dict
    记录表:dict
    陌生键:tuple

__all__=[#仅中文公开名
    '凭证文件名','文档版本','文档工具','断言无空字节',
    '渲染引用',
]


class 文档工具:
    '凭证 YAML 文档的解析、渲染辅助与结构比较'

    @staticmethod
    def 是否缺席(错误:OSError)->bool:
        '文件不存在。open 与 stat 的缺席都是 FileNotFoundError'
        return isinstance(错误,FileNotFoundError)

    @staticmethod
    def 解析凭证文档(文本:str)->凭证文档:
        """解析 versioned 凭证文档为 凭证文档。
        空文档是空存储；陌生顶层键收进陌生键，由调用方报告"""
        try:
            根=yaml.safe_load(文本)
        except yaml.YAMLError as 错误:
            raise 本地凭据错误('凭证文档无法解析'+描述yaml错误(错误))
        if 根 is None:
            return 凭证文档({},{},())
        if not isinstance(根,dict) or isinstance(根,list):
            raise TypeError('凭证文档的根必须是映射')
        键列表=list(根.keys())
        if len(键列表)==0:
            return 凭证文档({},{},())
        if 'version' not in 根:
            raise 本地凭据错误(
                f'凭证文档仍是旧的扁平布局。加上 version: {文档版本}，并把现有 {len(键列表)} 项放进 refs。值不用改。'
            )
        if 根['version']!=文档版本:
            raise 本地凭据错误(f'凭证文档的版本是 {根["version"]!r}，当前只读版本 {文档版本}')
        陌生键=tuple(键 for 键 in 键列表 if 键 not in ('version','refs','records'))
        return 凭证文档(
            _解析引用节(根['refs'] if 'refs' in 根 else None),
            _解析记录节(根['records'] if 'records' in 根 else None),
            陌生键,
        )

    @staticmethod
    def 渲染扁平迁移(文本:str)->str|None:
        '识别预发布扁平布局并渲染 version-1；否则 None'
        try:
            根=yaml.safe_load(文本)
        except yaml.YAMLError:
            return None
        if not isinstance(根,dict) or len(根)==0:
            return None
        for 行 in 文本.split('\n'):
            if 行.startswith('%') or 行.startswith('---') or 行.startswith('...'):
                return None
        for 键,值 in 根.items():
            文字键=键 if isinstance(键,str) else str(键)
            if 文字键=='version':
                return None
            try:
                凭证工具.凭证引用(文字键)
            except TypeError:
                return None
            if not isinstance(值,str) or len(值)==0:
                return None
        体='\n'.join(('' if 行=='' else '  '+行) for 行 in 文本.split('\n'))
        结果='version: '+str(文档版本)+'\nrefs:\n'+体
        if not 结果.endswith('\n'):
            结果=结果+'\n'
        return 结果

    @staticmethod
    def _节为映射(节:object,名:str)->dict:
        '节为普通映射；缺席与 null 都表示空'
        if 节 is None:
            return {}
        if not isinstance(节,dict) or isinstance(节,list):
            raise TypeError(f'凭证文档的 "{名}" 必须是映射')
        return 节

    @staticmethod
    def _断言字段(键:str,字段:dict,允许:tuple):
        '拒绝未知字段'
        for 名 in 字段.keys():
            if 名 not in 允许:
                raise 本地凭据错误(f'凭证记录 "{键}" 有未知字段 "{名}"')

    @staticmethod
    def 断言json值(何处:str,值:object,见过的身份:set):
        '拒绝无法 JSON 往返的载荷'
        if 值 is None or isinstance(值,(str,bool)):
            return
        if isinstance(值,int) and not isinstance(值,bool):
            return
        if isinstance(值,float):
            if 值==值 and 值 not in (float('inf'),float('-inf')):
                return
            raise TypeError(f'{何处}含有非有限数')
        if isinstance(值,(dict,list)):
            身份=id(值)
            if 身份 in 见过的身份:
                raise TypeError(f'{何处}含有循环引用')
            见过的身份.add(身份)
            if isinstance(值,dict):
                if type(值) is not dict:
                    raise TypeError(f'{何处}含有 JSON 无法表示的值')
                for 嵌 in 值.values():
                    文档工具.断言json值(何处,嵌,见过的身份)
            else:
                for 嵌 in 值:
                    文档工具.断言json值(何处,嵌,见过的身份)
            见过的身份.discard(身份)
            return
        raise TypeError(f'{何处}含有 JSON 无法表示的值')

    @staticmethod
    def _可编辑根(文本:str|None)->dict:
        '从缓存文本建可编辑根；盖版本戳'
        if 文本 is None:
            根={'version':文档版本}
        else:
            根=yaml.safe_load(文本) or {}
            if not isinstance(根,dict):
                根={}
            根['version']=文档版本
        return 根

    @staticmethod
    def _序列化(根:dict)->str:
        '序列化根映射'
        if 根.keys()=={'version'} or (len(根)==1 and 'version' in 根 and 'refs' not in 根 and 'records' not in 根):
            #空存储留着 version，下一启动才走 versioned 路径
            pass
        if 'refs' in 根 and (根['refs'] is None or 根['refs']=={}):
            del 根['refs']
        if 'records' in 根 and (根['records'] is None or 根['records']=={}):
            del 根['records']
        文本=yaml.safe_dump(根,allow_unicode=True,default_flow_style=False,sort_keys=False)
        if not 文本.endswith('\n'):
            文本=文本+'\n'
        return 文本

    @staticmethod
    def 渲染记录(文本:str|None,键:str,记录:接口密钥记录|授权记录|None)->str:
        '写入或删除一条记录'
        根=文档工具._可编辑根(文本)
        if 'records' not in 根 or type(根['records']) is not dict:
            根['records']={}
        if 记录 is None:
            根['records'].pop(键,None)
        else:
            根['records'][键]=记录.转字典()
        return 文档工具._序列化(根)

    @staticmethod
    def 读取文档文本(文件名:str)->str:
        '按 utf8 读文档'
        断言无空字节(文件名)
        with open(文件名,'r',encoding='utf-8',newline='') as 文件:
            return 文件.read()

    @staticmethod
    def 同json值(左:object,右:object)->bool:
        '两个已接纳 JSON 值的结构相等'
        if 左 is 右:
            return True
        if type(左)!=type(右):
            return False
        if isinstance(左,list):
            if len(左)!=len(右):
                return False
            return all(文档工具.同json值(左一,右一) for 左一,右一 in zip(左,右))
        if isinstance(左,dict):
            if set(左.keys())!=set(右.keys()):
                return False
            return all(文档工具.同json值(左[键],右[键]) for 键 in 左)
        return 左==右


def 断言无空字节(文件名:str):
    '空字节在到达操作系统之前拒绝'
    if '\0' in 文件名:
        raise ValueError('路径不能包含空字节')


def 描述yaml错误(错误:object)->str:
    '描述一次 YAML 解析失败，且不引用源文'
    标记=getattr(错误,'problem_mark',None)
    if 标记 is None:
        位置=''
    else:
        位置=f'，第 {标记.line+1} 行第 {标记.column+1} 列'#标记从 0 起，展示改成 1 起
    return type(错误).__name__+位置


def _解析引用节(节:object)->dict:
    '接纳 refs'
    条目={}
    for 键,值 in 文档工具._节为映射(节,'refs').items():
        文字键=键 if isinstance(键,str) else str(键)
        凭证工具.凭证引用(文字键)
        if not isinstance(值,str):
            raise TypeError(f'凭证引用 "{文字键}" 的值必须是字符串')
        if len(值)==0:
            raise 本地凭据错误(f'凭证引用 "{文字键}" 的值是空的，应删掉这个键')
        条目[文字键]=值
    return 条目


def _解析记录节(节:object)->dict:
    '接纳 records'
    条目={}
    for 键,值 in 文档工具._节为映射(节,'records').items():
        文字键=键 if isinstance(键,str) else str(键)
        凭证工具.解析凭证键(文字键)
        条目[文字键]=_解析记录(文字键,值)
    return 条目


def _解析记录(键:str,值:object)->接口密钥记录|授权记录:
    '接纳一条记录'
    if not isinstance(值,dict) or isinstance(值,list):
        raise TypeError(f'凭证记录 "{键}" 必须是映射')
    种类=值['kind'] if 'kind' in 值 else None
    if 种类=='api-key':
        文档工具._断言字段(键,值,('kind','key','env'))
        密钥=值['key'] if 'key' in 值 else None
        if 密钥 is not None and (not isinstance(密钥,str) or len(密钥)==0):
            raise TypeError(f'凭证记录 "{键}" 的 key 必须是非空字符串')
        环境=_解析记录环境(键,值['env'] if 'env' in 值 else None)
        return 接口密钥记录('api-key',密钥,环境)
    if 种类=='grant':
        文档工具._断言字段(键,值,('kind','payload'))
        if 'payload' not in 值:
            raise 本地凭据错误(f'凭证记录 "{键}" 没有 payload')
        文档工具.断言json值(f'凭证记录 "{键}" 的 payload',值['payload'],set())
        return 授权记录('grant',值['payload'])
    if 种类 is None:
        raise 本地凭据错误(f'凭证记录 "{键}" 没有 kind')
    raise 本地凭据错误(f'凭证记录 "{键}" 的 kind 未知：{种类!r}')


def _解析记录环境(键:str,环境:object)->tuple:
    'api-key 的 env 映射'
    if 环境 is None:
        return ()
    if not isinstance(环境,dict) or isinstance(环境,list):
        raise TypeError(f'凭证记录 "{键}" 的 env 必须是映射')
    解析=[]
    for 名,值 in 环境.items():
        文字名=名 if isinstance(名,str) else str(名)
        凭证工具.凭证引用(文字名)
        if not isinstance(值,str) or len(值)==0:
            raise TypeError(f'凭证记录 "{键}" 的环境 "{文字名}" 必须是非空字符串')
        解析.append(环境项(文字名,值))
    return tuple(解析)


def 断言可存api密钥(键:str,记录:接口密钥记录):
    '写前拒绝读路径不会接纳的 api-key'
    if 记录.密钥 is not None and len(记录.密钥)==0:
        raise TypeError(f'凭证记录 "{键}" 的 key 是空的，应省略该字段')
    for 一项 in 记录.环境:
        凭证工具.凭证引用(一项.名称)
        if len(一项.取值)==0:
            raise TypeError(f'凭证记录 "{键}" 的环境 "{一项.名称}" 必须是非空字符串')


def 渲染引用(文本:str|None,引用:str,值:str|None)->str:
    '设置或删除一条引用'
    根=文档工具._可编辑根(文本)
    if 'refs' not in 根 or type(根['refs']) is not dict:
        根['refs']={}
    if 值 is None:
        根['refs'].pop(引用,None)
    else:
        根['refs'][引用]=值
    return 文档工具._序列化(根)
