'预览的读取面：分页、整文件、以及渲染器自己的加载'
from ..文档.资源组 import 资源组

__all__=['文本面']

def 文本面(读取,完整读取,资源):
    '把预览面绑到一份分页读、完整字节读与资源组。槽位上的会话标识不用，地址自带会话'
    def 工厂(会话标识,存储):
        '每个标签一份读取世代。第一次读取才挂上 abort，用来忘掉桶'
        标签表={}
        def 读取们(标签标识,信号):
            '没有就创建，并在标签结束时忘掉'
            已有=标签表.get(标签标识)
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
            标签表[标签标识]=创建
            return 创建
        def 模式于(标签标识,信号,模式,渲染器标识=None):
            '模式或实现变了就作废在途读取并清空页'
            读取记录=读取们(标签标识,信号)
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
        def 读页(标签标识,文件,偏移,信号,观察版本=None):
            '读一页进存储。较新版本出现在第一行之后就从头再走'
            读取记录=模式于(标签标识,信号,'text-pages')
            世代=读取记录['generation']
            存储.加载中(标签标识,'text-pages',观察版本)
            结果=读取(文件['sessionId'],文件['path'],偏移,信号).等待()
            if 读取记录['generation']!=世代:
                return
            if not 结果['ok']:
                存储.已失败(标签标识,结果['error'])
                return
            值=结果['value']
            if 偏移!=1 and 读取记录['version'] is not None and 值['version']!=读取记录['version']:
                重开(标签标识,文件,信号,观察版本)
                return
            读取记录['version']=值['version']
            存储.页(标签标识,值)
        def 读全部(标签标识,文件,信号,观察版本=None):
            '为整文件渲染器读完整字节'
            读取记录=模式于(标签标识,信号,'bytes-complete')
            存储.加载中(标签标识,'bytes-complete',观察版本)
            try:
                结果=完整读取(文件,None).等待()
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
        def 重开(标签标识,文件,信号,观察版本=None,模式='text-pages'):
            '丢掉页并从第一行或整文件再读'
            读取记录=读取们(标签标识,信号)
            读取记录['generation']=读取记录['generation']+1
            读取记录['version']=None
            存储.重置(标签标识)
            if 模式=='text-pages':
                读页(标签标识,文件,1,信号,观察版本)
            else:
                读全部(标签标识,文件,信号,观察版本)
        def 加资源(标签标识,地址,信号):
            '观察一个渲染器依赖'
            读取们(标签标识,信号)['group'].添加(地址)
        def 设资源(标签标识,地址列表,信号):
            '换成这一组依赖'
            读取们(标签标识,信号)['group'].设置(地址列表)
        def 准备渲染器(标签标识,信号,渲染器标识,观察版本=None,重载=False):
            '渲染器自己加载，不读源字节'
            模式于(标签标识,信号,'renderer',渲染器标识)
            if 重载:
                存储.重置(标签标识)
            存储.加载中(标签标识,'renderer',观察版本,渲染器标识)
        def 重载全部(标签标识,文件,信号,观察版本=None):
            '丢掉旧的完整结果再读'
            重开(标签标识,文件,信号,观察版本,'bytes-complete')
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
