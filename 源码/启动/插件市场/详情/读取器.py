'条目详细介绍的读取与缓存：包文档、仓库 README，以及文档旁的图片'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,hashlib,threading
lazy from dataclasses import dataclass as 数据类
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....工具.标识构造 import 标识构造工具#运行时原样返回，不当成待解析标识
lazy from ....工具.插件详情 import 详情过大,详情拒绝,详情无效,详情图片,详情路径工具,包文档工具,读包文档
lazy import posixpath
lazy from dataclasses import replace as 换字段
lazy from .仓库地址 import 仓库地址工具
lazy from .仓库文件 import 仓库文件工具,期约结果工具
if 仅类型检查:
    from .仓库地址 import 详情位置,仓库读取选项,仓库记录

__all__=['详情读取器']

持久失败=(详情过大,详情拒绝,详情无效)#ttl 内再读仍会失败

@数据类(frozen=True)
class 详情限度:
    '详情正文、图片和缓存寿命'
    文档上限:object
    图片上限:object
    ttl毫秒:object

@数据类(frozen=True)
class 进行槽:
    '同一次读取的等待事件，和交给等待者的结果盒子'
    事件:object
    盒子:dict

class 详情读取器:
    '为一个服务缓存详细介绍和它旁边的图片'
    def __init__(自身,限度:详情限度,仓库选项:仓库读取选项):
        '记下大小、寿命和仓库读取选项'
        自身.限度=限度
        自身.仓库选项=仓库选项
        自身.结果表={}
        自身.进行中={}
        自身.文档表={}
        自身.表锁=threading.Lock()

    def 读取(自身,位置:详情位置,语言表:list,刷新:bool=False)->dict:
        '并发读共用一次。结果和会重复的失败缓存 ttl'
        #缓存键含文件、目录、仓库和语言；未过期的结果和持久失败都复用
        仓库=位置.仓库
        if isinstance(仓库,str):#manifest 是哨兵，不是仓库对象
            仓库键=仓库
        elif 仓库 is None:
            仓库键=''
        else:
            仓库键=仓库.网址+':'+仓库.目录
        文件源=位置.文件源
        文件键='' if 文件源 is None else 文件源.键
        缓存键=紧凑json编码([文件键,位置.目录 or '',仓库键,list(语言表)])
        现在=当前毫秒()
        缓存=自身.结果表.get(缓存键)
        if not 刷新 and 缓存 is not None and 缓存['expiresAt']>现在:
            if 'failure' in 缓存:
                raise 缓存['failure']
            if 缓存['value'].get('status')=='found':
                自身.使用(缓存['value']['document'])
            return 缓存['value']
        #锁内登记；已有进行中的就等那一次的值或错误
        with 自身.表锁:
            进行=自身.进行中.get(缓存键)
            if 进行 is None:
                进行=进行槽(threading.Event(),{})
                自身.进行中[缓存键]=进行
                负责=True
            else:
                负责=False
        if not 负责:
            进行.事件.wait()
            if '错误' in 进行.盒子:
                raise 进行.盒子['错误']
            return 进行.盒子['值']
        try:
            #本调用去解析；持久失败也写入缓存。离开时放开等待者
            读到=自身.解析(位置,语言表,自身.仓库选项.寿命)
            自身.记住(缓存键,{'value':读到,'expiresAt':当前毫秒()+自身.限度.ttl毫秒})
            进行.盒子['值']=读到
            return 读到
        except Exception as 错误:
            if isinstance(错误,持久失败):
                自身.记住(缓存键,{'failure':错误,'expiresAt':当前毫秒()+自身.限度.ttl毫秒})
            进行.盒子['错误']=错误
            raise
        finally:
            进行.事件.set()
            with 自身.表锁:
                if 自身.进行中.get(缓存键) is 进行:
                    del 自身.进行中[缓存键]

    def 图片(自身,标识:object,书写路径:str)->dict|None:
        '读文档旁的一张图。浏览器放弃请求也不会中断共享克隆'
        文档=自身.使用(标识构造工具.标识构造(标识))
        图片=None if 文档 is None else 详情图片(文档['path'],书写路径)
        if 文档 is None or 图片 is None:
            return None
        字节=期约结果工具.等到结果(文档['files'].读取(图片['path'],自身.限度.图片上限,自身.仓库选项.寿命))
        if 字节 is None:
            return None
        return {'bytes':字节,'mediaType':图片['mediaType']}

    def 使用(自身,标识:object)->dict|None:
        '标记文档被用过，并忘掉超过 ttl 没人用的标识'
        现在=当前毫秒()
        for 已知,文档 in list(自身.文档表.items()):
            if 现在-文档['usedAt']>自身.限度.ttl毫秒:
                del 自身.文档表[已知]
        文档=自身.文档表.get(标识)
        if 文档 is not None:
            文档['usedAt']=现在
        return 文档

    def 记住(自身,键:str,读取:dict):
        '缓存一次读取，并丢掉已过期的'
        现在=当前毫秒()
        for 已有键,已有 in list(自身.结果表.items()):
            if 已有['expiresAt']<=现在:
                del 自身.结果表[已有键]
        自身.结果表[键]=读取

    def 解析(自身,位置:详情位置,语言表:list,信号:object)->dict:
        '先包文档，再仓库 README'
        文件源=位置.文件源
        目录=位置.目录 or ''
        仓库=None if 位置.仓库=='manifest' else 位置.仓库
        if 文件源 is not None:
            文档=期约结果工具.等到结果(读包文档(文件源,目录,语言表,自身.限度.文档上限,信号))
            if 文档 is not None:
                return 自身.找到(文档['origin'],文件源,文档['path'],文档['markdown'])
            if 位置.仓库=='manifest':
                仓库=自身.清单仓库于(文件源,目录,信号)
        if 仓库 is None:
            return {'status':'none'}
        来源=仓库文件工具.仓库文件(仓库,None,自身.仓库选项)
        自述=期约结果工具.等到结果(来源.读自述(仓库.目录,自身.限度.文档上限,信号))
        if 自述 is None:
            return {'status':'none'}
        return 自身.找到('repository',来源,自述['path'],包文档工具.取markdown(自述['bytes']))

    def 清单仓库于(自身,文件源:object,目录:str,信号:object)->仓库记录|None:
        '从包的 package.json 读 repository。读不懂则没有仓库'
        字节=期约结果工具.等到结果(文件源.读取(详情路径工具.拼接路径(目录,'package.json'),自身.限度.文档上限,信号))
        if 字节 is None:
            return None
        try:
            清单=json.loads(字节.decode('utf-8'))
        except (UnicodeDecodeError,json.JSONDecodeError):
            return None
        if not isinstance(清单,dict):
            return None
        值=清单.get('repository')
        if isinstance(值,dict):
            声明=值.get('url')
            目录值=值.get('directory')
        else:
            声明=值
            目录值=None
        if not isinstance(声明,str):
            return None
        仓库=仓库地址工具.仓库于(声明)
        if 仓库 is None:
            return None
        目录=''
        if isinstance(目录值,str):
            规范=posixpath.normalize(目录值.replace('\\','/')).rstrip('/')
            if 规范 in ('.',''):
                规范=''
            elif 规范=='..' or 规范.startswith('../') or posixpath.isabs(规范):
                规范=None
            目录='' if 规范 is None else 规范
        return 换字段(仓库,目录=目录)

    def 找到(自身,来源:str,文件源:object,路径:str,markdown:str)->dict:
        '登记文档标识。标识在 ttl 内被读到或被图片引用就继续有效'
        摘要=hashlib.sha256((str(文件源.键)+'\0'+路径).encode('utf-8')).hexdigest()[:32]
        标识=标识构造工具.标识构造(摘要)
        自身.文档表[标识]={'files':文件源,'path':路径,'usedAt':当前毫秒()}
        自身.使用(标识)#顺手清掉过期标识
        return {'status':'found','origin':来源,'markdown':markdown,'document':标识}
