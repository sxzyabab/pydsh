'凭证 YAML 文档的解析、渲染与仅所有者权限检查'
import os,io,copy
import yaml
from ..凭据 import 凭证引用,解析凭证键
from .异常 import 本地凭据错误
from ...工具.主目录路径 import 规范化监视路径

凭证文件名='.credentials.yaml'#harness 主目录内凭证文档的基名
文档版本=1#本构建读写的布局版本
组其他人位=0o077#所有者以外的权限位
字符串流=io.StringIO

__all__=[#仅中文公开名
    '凭证文件名','文档版本','是否缺席','断言无空字节',
    '解析凭证文档','渲染扁平迁移','渲染引用','渲染记录',
    '读取文档文本','断言仅所有者','同json值',
]


def 是否缺席(错误):
    '文件不存在。open 与 stat 的缺席都是 FileNotFoundError'
    return isinstance(错误,FileNotFoundError)


def 断言无空字节(文件名):
    '空字节在到达操作系统之前拒绝'
    if '\0' in 文件名:
        raise ValueError('路径不能包含空字节')


def 描述yaml错误(错误):
    '描述一次 YAML 解析失败，且不引用源文'
    标记=getattr(错误,'problem_mark',None)
    if 标记 is None:
        位置=''
    else:
        位置=f'，第 {标记.line+1} 行第 {标记.column+1} 列'#标记从 0 起，展示改成 1 起
    return type(错误).__name__+位置


def 解析凭证文档(文本):
    """解析 versioned 凭证文档为 {refs, records}。
    空文档是空存储"""
    try:
        根=yaml.safe_load(文本)
    except yaml.YAMLError as 错误:
        raise 本地凭据错误('凭证文档无法解析'+描述yaml错误(错误))
    if 根 is None:
        return {'refs':{},'records':{}}
    if not isinstance(根,dict) or isinstance(根,list):
        raise TypeError('凭证文档的根必须是映射')
    键列表=list(根.keys())
    if len(键列表)==0:
        return {'refs':{},'records':{}}
    if 'version' not in 根:
        raise 本地凭据错误(
            f'凭证文档仍是旧的扁平布局。加上 version: {文档版本}，并把现有 {len(键列表)} 项放进 refs。值不用改。'
        )
    if 根['version']!=文档版本:
        raise 本地凭据错误(f'凭证文档的版本是 {根["version"]!r}，当前只读版本 {文档版本}')
    for 键 in 键列表:
        if 键 not in ('version','refs','records'):
            raise 本地凭据错误(f'凭证文档有未知的顶层键 "{键}"')
    return {
        'refs':_解析引用节(根.get('refs')),
        'records':_解析记录节(根.get('records')),
    }


def 渲染扁平迁移(文本):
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
            凭证引用(文字键)
        except TypeError:
            return None
        if not isinstance(值,str) or len(值)==0:
            return None
    体='\n'.join(('' if 行=='' else '  '+行) for 行 in 文本.split('\n'))
    结果='version: '+str(文档版本)+'\nrefs:\n'+体
    if not 结果.endswith('\n'):
        结果=结果+'\n'
    return 结果


def _节为映射(节,名):
    '节为普通映射；缺席与 null 都表示空'
    if 节 is None:
        return {}
    if not isinstance(节,dict) or isinstance(节,list):
        raise TypeError(f'凭证文档的 "{名}" 必须是映射')
    return 节


def _解析引用节(节):
    '接纳 refs'
    条目={}
    for 键,值 in _节为映射(节,'refs').items():
        文字键=键 if isinstance(键,str) else str(键)
        凭证引用(文字键)
        if not isinstance(值,str):
            raise TypeError(f'凭证引用 "{文字键}" 的值必须是字符串')
        if len(值)==0:
            raise 本地凭据错误(f'凭证引用 "{文字键}" 的值是空的，应删掉这个键')
        条目[文字键]=值
    return 条目


def _解析记录节(节):
    '接纳 records'
    条目={}
    for 键,值 in _节为映射(节,'records').items():
        文字键=键 if isinstance(键,str) else str(键)
        解析凭证键(文字键)
        条目[文字键]=_解析记录(文字键,值)
    return 条目


def _解析记录(键,值):
    '接纳一条记录'
    if not isinstance(值,dict) or isinstance(值,list):
        raise TypeError(f'凭证记录 "{键}" 必须是映射')
    种类=值.get('kind')
    if 种类=='api-key':
        _断言字段(键,值,('kind','key','env'))
        密钥=值.get('key')
        if 密钥 is not None and (not isinstance(密钥,str) or len(密钥)==0):
            raise TypeError(f'凭证记录 "{键}" 的 key 必须是非空字符串')
        环境=_解析记录环境(键,值.get('env'))
        记录={'kind':'api-key'}
        if 密钥 is not None:
            记录['key']=密钥
        if 环境 is not None:
            记录['env']=环境
        return 记录
    if 种类=='grant':
        _断言字段(键,值,('kind','payload'))
        if 'payload' not in 值:
            raise 本地凭据错误(f'凭证记录 "{键}" 没有 payload')
        断言json值(f'凭证记录 "{键}" 的 payload',值['payload'],set())
        return {'kind':'grant','payload':值['payload']}
    if 种类 is None:
        raise 本地凭据错误(f'凭证记录 "{键}" 没有 kind')
    raise 本地凭据错误(f'凭证记录 "{键}" 的 kind 未知：{种类!r}')


def _断言字段(键,字段,允许):
    '拒绝未知字段'
    for 名 in 字段.keys():
        if 名 not in 允许:
            raise 本地凭据错误(f'凭证记录 "{键}" 有未知字段 "{名}"')


def _解析记录环境(键,环境):
    'api-key 的 env 映射'
    if 环境 is None:
        return None
    if not isinstance(环境,dict) or isinstance(环境,list):
        raise TypeError(f'凭证记录 "{键}" 的 env 必须是映射')
    解析={}
    for 名,值 in 环境.items():
        文字名=名 if isinstance(名,str) else str(名)
        凭证引用(文字名)
        if not isinstance(值,str) or len(值)==0:
            raise TypeError(f'凭证记录 "{键}" 的环境 "{文字名}" 必须是非空字符串')
        解析[文字名]=值
    return 解析


def 断言可存api密钥(键,记录):
    '写前拒绝读路径不会接纳的 api-key'
    if 'key' in 记录 and 记录['key'] is not None and len(记录['key'])==0:
        raise TypeError(f'凭证记录 "{键}" 的 key 是空的，应省略该字段')
    for 名,值 in (记录.get('env') or {}).items():
        凭证引用(名)
        if len(值)==0:
            raise TypeError(f'凭证记录 "{键}" 的环境 "{名}" 必须是非空字符串')


def 断言json值(何处,值,见过的身份):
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
                断言json值(何处,嵌,见过的身份)
        else:
            for 嵌 in 值:
                断言json值(何处,嵌,见过的身份)
        见过的身份.discard(身份)
        return
    raise TypeError(f'{何处}含有 JSON 无法表示的值')


def _可编辑根(文本):
    '从缓存文本建可编辑根；盖版本戳'
    if 文本 is None:
        根={'version':文档版本}
    else:
        根=yaml.safe_load(文本) or {}
        if not isinstance(根,dict):
            根={}
        根['version']=文档版本
    return 根


def _序列化(根):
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


def 渲染引用(文本,引用,值):
    '设置或删除一条引用'
    根=_可编辑根(文本)
    if 'refs' not in 根 or not isinstance(根.get('refs'),dict):
        根['refs']={}
    if 值 is None:
        根['refs'].pop(引用,None)
    else:
        根['refs'][引用]=值
    return _序列化(根)


def 渲染记录(文本,键,记录):
    '写入或删除一条记录'
    根=_可编辑根(文本)
    if 'records' not in 根 or not isinstance(根.get('records'),dict):
        根['records']={}
    if 记录 is None:
        根['records'].pop(键,None)
    else:
        根['records'][键]=copy.deepcopy(记录)
    return _序列化(根)


def 读取文档文本(文件名):
    '按 utf8 读文档'
    断言无空字节(文件名)
    with open(文件名,'r',encoding='utf-8',newline='') as 文件:
        return 文件.read()


def 断言仅所有者(文件名):
    '拒绝其他 OS 用户也能读的凭证文档'
    断言无空字节(文件名)
    try:
        模式=os.stat(文件名).st_mode
    except FileNotFoundError:
        规范化监视路径(文件名)
        return
    if os.name=='nt':#Windows 没有这组 Unix mode 位
        return
    越权=模式&组其他人位
    if 越权==0:
        return
    八进制=format(模式&0o777,'o')
    raise 本地凭据错误(f'凭证文档权限超出所有者（当前模式 {八进制}），请先收成仅所有者可读再启动')


def 同json值(左,右):
    '两个已接纳 JSON 值的结构相等'
    if 左 is 右:
        return True
    if type(左)!=type(右):
        return False
    if isinstance(左,list):
        if len(左)!=len(右):
            return False
        return all(同json值(a,b) for a,b in zip(左,右))
    if isinstance(左,dict):
        if set(左.keys())!=set(右.keys()):
            return False
        return all(同json值(左[k],右[k]) for k in 左)
    return 左==右


# 兼容旧名
渲染文档=渲染引用
