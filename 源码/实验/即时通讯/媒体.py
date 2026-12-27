'媒体准入：已存消息里的媒体引用、稳定的 #序号.位次 标识，以及经平台取回并落成附件的下载'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import base64
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .协议 import 即时通讯配置
from ...附件.附件 import 保存图像附件,保存文件附件
from ...附件.附件 import 附件错误
from .异常 import 即时通讯错误,即时通讯准入错误,即时通讯不可用
from .媒体来源 import 准入来源,系统解析器,来源被拒错误
from .协议 import 拆分键

__all__=['媒体种类','媒体引用于','媒体引用表','媒体标签','解析媒体标识','嗅探图片类型','媒体存储']

图片媒体类型=('image/png','image/jpeg','image/webp','image/gif')
种类标签={'image':'图片','file':'文件','audio':'语音','video':'视频'}
媒体种类表={'img':'image','file':'file','audio':'audio','video':'video'}

_媒体标识=None

def 媒体种类(节点:dict)->str|None:
    '一个元素是不是可下载的媒体，是的话返回它的种类'
    return 媒体种类表.get(节点.get('type'))

def 显示名(种类:str,属性:dict)->str|None:
    '媒体元素的显示名：图片用 alt，其余用 name'
    值=属性.get('alt') if 种类=='image' else 属性.get('name')
    if isinstance(值,str) and len(值.strip())>0:
        return 值
    return None

def 媒体引用于(消息:dict,节点:dict,种类:str,位次:int)->dict:
    '一条消息里第 位次（从 1 起）个媒体元素的引用。格式化器按同一顺序编号，所以标签与读取总对得上'
    属性=节点.get('attrs') or {}
    引用={
        'message':消息['key'],
        'chat':消息['chat']['key'],
        'seq':消息['seq'],
        'index':位次,
        'kind':种类,
        'src':属性['src'] if isinstance(属性.get('src'),str) else '',
    }
    名字=显示名(种类,属性)
    if 名字 is not None:
        引用['name']=名字
    return 引用

def 媒体引用表(消息:dict)->list:
    '一条消息按内容顺序的全部媒体引用'
    引用=[]
    def 访问(节点:dict):
        种类=媒体种类(节点)
        if 种类 is not None:
            引用.append(媒体引用于(消息,节点,种类,len(引用)+1))
        for 子节点 in (节点.get('children') or []):
            访问(子节点)
    for 子节点 in (消息['content'].get('children') or []):
        访问(子节点)
    return 引用

def 收拢名字(名字:str|None)->str|None:
    '显示名压成一行并有界，标签就不会打断消息正文'
    if 名字 is None:
        return None
    折叠=' '.join(名字.split())
    if len(折叠)==0:
        return None
    return 折叠[:39]+'…' if len(折叠)>40 else 折叠

def 媒体标签(引用:dict)->str:
    '给模型看的稳定标签：[图片 #12.1]、[文件 #12.2 report.pdf]'
    标识='#'+str(引用['seq'])+'.'+str(引用['index'])
    名字=收拢名字(引用.get('name'))
    尾巴='' if 名字 is None else ' '+名字
    return '['+种类标签[引用['kind']]+' '+标识+尾巴+']'

def 解析媒体标识(标识:str)->dict|None:
    '把 #12.1 / 12.1 / 12 解析成序号与位次；12 指消息 12 的第一个媒体元素'
    文本=标识.strip()
    if 文本.startswith('#'):
        文本=文本[1:]
    段=文本.split('.')
    if len(段)>2 or any(len(项)==0 or not 项.isdigit() for 项 in 段):
        return None
    序号=int(段[0])
    位次=1 if len(段)==1 else int(段[1])
    if 位次<1:
        return None
    return {'seq':序号,'index':位次}

def 嗅探图片类型(数据:bytes)->str|None:
    '只按字节认附件服务接受的栅格格式，不按名字或报文头'
    if 数据[:8]==bytes((0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a)):
        return 'image/png'
    if 数据[:3]==bytes((0xff,0xd8,0xff)):
        return 'image/jpeg'
    if 数据[:6] in (b'GIF87a',b'GIF89a'):
        return 'image/gif'
    if 数据[:4]==b'RIFF' and 数据[8:12]==b'WEBP':
        return 'image/webp'
    return None

################################ 媒体存储 ################################

class 媒体存储:
    '按 config.media 下载已存消息的媒体并落成附件'

    def __init__(自身,上下文:上下文,配置:即时通讯配置):
        '宿主服务按名读取：附件、即时通讯宿主'
        自身.上下文=上下文
        自身.配置=配置

    def 准入(自身,引用表:list)->list:
        '按顺序下载全部引用；下载关掉时全部跳过。取不回来的项在 skipped 里说明原因'
        限额=自身.配置.媒体
        if not 限额.下载:
            return [{'ref':引用,'skipped':'disabled'} for 引用 in 引用表]
        结果=[]
        已准入=0
        for 引用 in 引用表:
            if 已准入>=限额.最大项数:
                结果.append({'ref':引用,'skipped':'limit'})
                continue
            已准入=已准入+1
            结果.append(自身.按种类准入(引用,'image' if 引用['kind']=='image' else 'file'))
        return 结果

    def 读取图片(自身,聊天:str,标识:str,判定:可调用|None=None)->dict:
        '把聊天里的一个稳定标识当图片解析'
        引用=自身.定位元素(聊天,标识,判定)
        if 引用['kind']!='image':
            return {'ref':引用,'skipped':'unsupported'}
        if not 自身.配置.媒体.下载:
            return {'ref':引用,'skipped':'disabled'}
        return 自身.按种类准入(引用,'image')

    def 读取文件(自身,聊天:str,标识:str,判定:可调用|None=None)->dict:
        '把聊天里的一个稳定标识当文件解析：任何种类都按原字节保留'
        引用=自身.定位元素(聊天,标识,判定)
        if not 自身.配置.媒体.下载:
            return {'ref':引用,'skipped':'disabled'}
        return 自身.按种类准入(引用,'file')

    def 定位元素(自身,聊天:str,标识:str,判定:可调用|None)->dict:
        '一个稳定标识在该聊天里指的那个媒体元素'
        解析=解析媒体标识(标识)
        if 解析 is None:
            raise 即时通讯准入错误(f'{标识!r} 不是 12.1 这样的媒体标识')
        宿主=自身.上下文.获取服务('im')
        if 宿主 is None:
            raise 即时通讯不可用('读取已存媒体需要已挂载的 im 服务')
        存储中=宿主.存储.之后(聊天,解析['seq']-1,1)
        消息=None
        for 候选 in 存储中:
            if 候选['seq']==解析['seq']:
                消息=候选
                break
        if 消息 is None:
            raise 即时通讯准入错误(f'聊天 {聊天} 没有序号为 #{解析["seq"]} 的已存消息')
        if 判定 is not None and not 判定(消息):
            raise 即时通讯准入错误(f'#{解析["seq"]} 在本会话获准的线程之外')
        for 引用 in 媒体引用表(消息):
            if 引用['index']==解析['index']:
                return 引用
        raise 即时通讯准入错误(f'#{解析["seq"]} 没有第 {解析["index"]} 个媒体元素')

    def 按种类准入(自身,引用:dict,作为:str)->dict:
        '取回一个引用，按 maxBytes 限长，再交给附件面落成图片或原字节文件'
        try:
            取回=自身.取回(引用)
        except 来源被拒错误 as 错误:
            return {'ref':引用,'skipped':str(错误)}
        except OSError as 错误:
            #传输层失败对读取方就是这一项跳过了，其余项照常
            return {'ref':引用,'skipped':str(错误)}
        字节数=len(取回['data'])
        if 字节数>自身.配置.媒体.最大字节:
            return {'ref':引用,'bytes':字节数,'skipped':'too-large'}
        附件=自身.上下文.获取服务('attachments')
        if 作为=='image':
            return 自身.存图片(引用,取回,附件)
        return 自身.存文件(引用,取回,附件)

    def 取回(自身,引用:dict)->dict:
        '取一个引用的字节。来源先过准入，再按 media.timeoutMs 取回'
        来源=引用['src']
        准入来源(来源,自身.配置.媒体.来源,{
            'timeout':自身.配置.媒体.超时毫秒,
            'resolve':系统解析器,
            'receiver':自身.接收方(引用['chat']) if 来源.strip().startswith('satori:') else None,
        })
        返回={'data':None}
        if 来源.strip().startswith('data:'):
            返回['data']=解码data网址(来源)
            return 返回
        if 来源.strip().startswith('base64:'):
            返回['data']=base64.b64decode(来源.strip()[len('base64:'):])
            return 返回
        raise 来源被拒错误(f'{来源[:120]} 不是本部署为收到消息取回的资源类型')

    def 接收方(自身,聊天:str)->dict|None:
        '收到这个聊天消息的机器人的平台路由；机器人没挂载就是 None，它的 satori 来源全部拒掉'
        宿主=自身.上下文.获取服务('im')
        if 宿主 is None:
            return None
        try:
            机器人=宿主.机器人(聊天)
        except 即时通讯错误:
            return None
        return {'platform':机器人['platform'],'selfId':机器人['selfId']}

    def 存图片(自身,引用:dict,取回:dict,附件:object)->dict:
        '一张下载好的图片：嗅探栅格格式，再把规范化字节存成耐久附件'
        字节数=len(取回['data'])
        媒体类型=嗅探图片类型(取回['data'])
        if 媒体类型 is None:
            结果={'ref':引用,'bytes':字节数,'skipped':'unsupported'}
            if 取回.get('mime') is not None:
                结果['mime']=取回['mime']
            return 结果
        if 附件 is None:
            return {'ref':引用,'mime':媒体类型,'bytes':字节数,'skipped':'unavailable'}
        输入=保存图像附件(取回['data'],媒体类型,引用.get('name'))
        引用表=附件.保存图像批次([输入])
        if len(引用表)==0:
            return {'ref':引用,'mime':媒体类型,'bytes':字节数,'skipped':'persistence'}
        return {'ref':引用,'image':{'type':'image','attachment':引用表[0].转字典()},'mime':媒体类型,'bytes':字节数}

    def 存文件(自身,引用:dict,取回:dict,附件:object)->dict:
        '一份非图片媒体：把原字节存成耐久文件，由附件面交出宿主路径'
        字节数=len(取回['data'])
        if 附件 is None:
            结果={'ref':引用,'bytes':字节数,'skipped':'unavailable'}
            if 取回.get('mime') is not None:
                结果['mime']=取回['mime']
            return 结果
        try:
            附件引用=附件.保存文件(保存文件附件(取回['data'],引用.get('name')))
        except 附件错误:
            #后端没有原字节文件能力时，这一项按跳过报给调用方，而不是让整个读取失败
            结果={'ref':引用,'bytes':字节数,'skipped':'unavailable'}
            if 取回.get('mime') is not None:
                结果['mime']=取回['mime']
            return 结果
        结果={'ref':引用,'file':{'type':'file','attachment':附件引用},'bytes':字节数,'data':取回['data']}
        if 取回.get('mime') is not None:
            结果['mime']=取回['mime']
        return 结果

    def 文件宿主路径(自身,附件引用:object)->str|None:
        '已存原字节文件的宿主路径；后端不提供就是 None'
        附件=自身.上下文.获取服务('attachments')
        if 附件 is None:
            return None
        return 附件.文件宿主路径(附件引用)


def 解码data网址(来源:str)->bytes:
    '把 data:媒体类型;base64,载荷 解成字节'
    逗号=来源.find(',')
    if 逗号<0:
        raise 来源被拒错误('data 网址缺少逗号分隔的载荷')
    头=来源[:逗号]
    if ';base64' not in 头:
        raise 来源被拒错误('data 网址只接受 base64 载荷')
    try:
        return base64.b64decode(来源[逗号+1:])
    except ValueError as 错误:
        raise 来源被拒错误(f'data 网址的载荷不是合法 base64：{错误}') from None
