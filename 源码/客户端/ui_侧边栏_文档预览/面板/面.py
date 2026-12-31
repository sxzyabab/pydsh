'预览的读取面：分页、整文件、以及渲染器自己的加载'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..文档.资源组 import 资源组
lazy from ..状态.存储 import 文本存储

__all__=['文本面']

def 文本面(读取:可调用,完整读取:可调用,资源:object)->可调用:
    '把预览面绑到一份分页读、完整字节读与资源组。槽位上的会话标识不用，地址自带会话'
    def 工厂(会话标识:object,存储:文本存储)->dict:
        '每个标签一份读取世代。第一次读取才挂上 abort，用来忘掉桶'
        标签记录表={}
        def 读取们(标签标识:object)->dict:
            '没有就创建，并在标签结束时忘掉'
            已有=标签记录表.get(标签标识)
            if 已有 is not None:
                return 已有
            def 资源变了():
                存储.资源已变(标签标识)
            创建={
                'generation':0,
                'version':None,
                'mode':'text-pages',
                'group':资源组(资源,资源变了),
            }
            标签记录表[标签标识]=创建
            return 创建
        def 模式于(标签标识:object,模式:str,渲染器标识:object=None)->dict:
            '模式或实现变了就作废在途读取并清空页'
            读取记录=读取们(标签标识)
            原渲染器=读取记录.get('rendererId')
            if 读取记录['mode']!=模式 or 原渲染器!=渲染器标识:
                if 渲染器标识 is None:
                    if 'rendererId' in 读取记录:
                        del 读取记录['rendererId']
                else:
                    读取记录['rendererId']=渲染器标识
                读取记录['mode']=模式
                读取记录['generation']=读取记录['generation']+1
                读取记录['version']=None
                存储.重置(标签标识)
            return 读取记录
        def 读页(标签标识:object,文件:dict,偏移:int,观察版本:object=None):
            '读一页进存储。较新版本出现在第一行之后就从头再走'
            读取记录=模式于(标签标识,'text-pages')
            世代=读取记录['generation']
            存储.加载中(标签标识,'text-pages',观察版本)
            结果=读取(文件['sessionId'],文件['path'],偏移).等待()
            if 读取记录['generation']!=世代:
                return
            if not 结果['ok']:
                存储.已失败(标签标识,结果['error'])
                return
            值=结果['value']
            if 偏移!=1 and 读取记录['version'] is not None and 值['version']!=读取记录['version']:
                重开(标签标识,文件,观察版本)
                return
            读取记录['version']=值['version']
            存储.页(标签标识,值)
        def 读全部(标签标识:object,文件:dict,观察版本:object=None):
            '为整文件渲染器读完整字节'
            读取记录=模式于(标签标识,'bytes-complete')
            存储.加载中(标签标识,'bytes-complete',观察版本)
            try:
                结果=完整读取(文件).等待()
            except Exception as 错误:
                存储.已失败(标签标识,{
                    'name':'RemoteError',
                    'isDSHRemoteError':True,
                    'code':'gateway/internal',
                    'message':str(错误),
                    'details':{},
                })
                return
            if not 结果['ok']:
                存储.已失败(标签标识,结果['error'])
                return
            文件结果=结果['value']
            读取记录['version']=文件结果['version']
            存储.完成(标签标识,文件结果)
        def 重开(标签标识:object,文件:dict,观察版本:object=None,模式:str='text-pages'):
            '丢掉页并从第一行或整文件再读'
            读取记录=读取们(标签标识)
            读取记录['generation']=读取记录['generation']+1
            读取记录['version']=None
            存储.重置(标签标识)
            if 模式=='text-pages':
                读页(标签标识,文件,1,观察版本)
            else:
                读全部(标签标识,文件,观察版本)
        def 加资源(标签标识:object,地址:str):
            '观察一个渲染器依赖'
            读取们(标签标识)['group'].添加(地址)
        def 设资源(标签标识:object,地址列表:list):
            '换成这一组依赖'
            读取们(标签标识)['group'].设置(地址列表)
        def 准备渲染器(标签标识:object,渲染器标识:object,观察版本:object=None,重载:bool=False):
            '渲染器自己加载，不读源字节'
            模式于(标签标识,'renderer',渲染器标识)
            if 重载:
                存储.重置(标签标识)
            存储.加载中(标签标识,'renderer',观察版本,渲染器标识)
        def 重载全部(标签标识:object,文件:dict,观察版本:object=None):
            '丢掉旧的完整结果再读'
            重开(标签标识,文件,观察版本,'bytes-complete')
        return {
            'addResource':加资源,
            'setResources':设资源,
            'loadPage':读页,
            'reloadPages':重开,
            'loadAll':读全部,
            'prepareRenderer':准备渲染器,
            'reloadAll':重载全部,
        }
    return 工厂
