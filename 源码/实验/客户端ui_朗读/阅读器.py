'''一次只读一条回复。逐段合成、逐段播放，所以停掉之后后面的段不会被提交。

一段的音频由 朗读音 元素自己播；播完它叫醒阅读器，阅读器再取下一段，界面侧不轮询。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import base64
lazy from .播放器 import 波形工具
lazy from .状态 import 朗读变了
lazy from .异常 import 朗读界面错误
lazy from ...实验.朗读 import 朗读目标,试听请求,合成段请求
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .状态 import 朗读状态

__all__=['阅读器']


class 阅读器:
    '朗读的唯一状态主人。所有朗读控件读同一份，一次只有一条回复在读'
    def __init__(自身,上下文:上下文,读服务:可调用,朗读状态:朗读状态):
        '记下宿主服务与可用性读口'
        自身.上下文=上下文
        自身.读服务=读服务
        自身.朗读状态=朗读状态
        自身.在读=None#正在读的那条消息与阶段
        自身.计划=None#这一次的朗读计划
        自身.下一段=0#下一个要合成播放的段号
        自身.音频=None#这一轮要播的那一段：段序号、地址与采样率
        自身.试听中=None#正在试听的音色与阶段
        自身.试听音频=None#试听那一段的地址
        自身.提示=None#最近一条还没被看见的朗读提示
        自身.试听提示=None#最近一条还没被看见的试听失败
        自身.序号=0#区分同类提示的先后

    ################################ 读取 ################################

    def 读在读(自身,会话标识:str,消息标识:str)->str|None:
        '这条消息正在读时交出阶段，否则交出 None'
        在读=自身.在读
        if 在读 is None or 在读['会话标识']!=会话标识 or 在读['消息标识']!=消息标识:
            return None
        return 在读['阶段']

    def 读音频(自身)->dict|None:
        '这一轮要播的那一段。段序号换一代，页面就换一个音频元素'
        return 自身.音频

    def 读试听(自身)->dict|None:
        '正在试听的音色与阶段；没在试听就是 None'
        return 自身.试听中

    def 读试听音频(自身)->dict|None:
        '试听那一段的地址；没有就是 None'
        return 自身.试听音频

    def 读提示(自身,会话标识:str)->dict|None:
        '这条会话还没被看见的提示'
        提示=自身.提示
        if 提示 is None or 提示['会话标识']!=会话标识:
            return None
        return 提示

    def 读试听提示(自身)->dict|None:
        '试听失败那条提示，与朗读提示分开'
        return 自身.试听提示

    ################################ 朗读 ################################

    def 切换(自身,会话标识:str,消息标识:str):
        '正在读这条就停；否则从头读它，并停掉别的朗读与试听'
        已在读=自身.读在读(会话标识,消息标识) is not None
        自身.停()
        if 已在读:
            return
        自身.停试听()
        自身.提示=None
        自身.计划=None
        自身.下一段=0
        自身.在读={'会话标识':会话标识,'消息标识':消息标识,'阶段':'loading'}
        自身.发出()
        try:
            自身.计划=自身.读服务().做计划(朗读目标(会话标识,消息标识))
        except Exception as 错误:
            自身.结束(自身.说明(错误))
            return
        if len(自身.计划.段表)==0:
            自身.结束('这条回复没有可朗读的文字')
            return
        自身.播下一段()

    def 停(自身):
        '停掉这一次朗读。重复调用是空操作'
        if 自身.在读 is None:
            return
        自身.在读=None
        自身.计划=None
        自身.下一段=0
        自身.音频=None
        自身.发出()

    def 离开(自身,会话标识:str):
        '用户离开这条会话：停掉它的朗读，并收掉它的提示'
        在读=自身.在读
        if 在读 is not None and 在读['会话标识']==会话标识:
            自身.停()
        提示=自身.提示
        if 提示 is not None and 提示['会话标识']==会话标识:
            自身.提示=None
            自身.发出()

    def 退役提示(自身,序号:int):
        '朗读提示被看过之后退役。更新的那条留着'
        if 自身.提示 is not None and 自身.提示['序号']==序号:
            自身.提示=None
            自身.发出()

    def 退役试听提示(自身,序号:int):
        '试听失败提示被看过之后退役'
        if 自身.试听提示 is not None and 自身.试听提示['序号']==序号:
            自身.试听提示=None
            自身.发出()

    ################################ 试听 ################################

    def 试听(自身,音色:str,语言:str):
        '试听一个音色。同一个音色再点一次就停掉'
        同音色=自身.试听中 is not None and 自身.试听中['音色']==音色
        自身.停试听()
        if 同音色:
            return
        自身.停()
        自身.试听提示=None
        自身.试听中={'音色':音色,'阶段':'loading'}
        自身.发出()
        try:
            帧表=自身.收帧(自身.读服务().试听(试听请求(音色,语言)))
            自身.序号=自身.序号+1
            自身.试听音频={'序号':自身.序号,'地址':波形工具.波形地址(帧表,自身.采样率()),'到点':自身.试听播完}
        except Exception as 错误:
            自身.试听中=None
            自身.落试听提示(自身.试听说明(错误))
            自身.发出()
            return
        自身.试听中={'音色':音色,'阶段':'playing'}
        自身.发出()

    def 试听播完(自身,事件:object=None):
        '试听这一段播完了，收起试听态'
        自身.停试听()

    def 停试听(自身):
        '停掉试听。朗读不受影响'
        if 自身.试听中 is None:
            return
        自身.试听中=None
        自身.试听音频=None
        自身.发出()

    def 保存音色(自身,音色:str)->bool:
        '把音色存到宿主。宿主拒绝时说一句，交出是否成功'
        try:
            自身.读服务().配置音色(音色)
        except Exception:
            自身.落试听提示('音色没有保存，请稍后再试')
            自身.发出()
            return False
        自身.发出()
        return True

    def 拆除(自身):
        '卸载时停掉一切'
        自身.停()
        自身.停试听()
        自身.提示=None
        自身.试听提示=None

    ################################ 内部 ################################

    def 播下一段(自身):
        '合成计划里的下一段并交出它的地址；没有下一段就干净收尾'
        if 自身.在读 is None:
            return
        段表=自身.计划.段表
        if 自身.下一段>=len(段表):
            自身.结束(None)
            return
        段=段表[自身.下一段]
        请求=合成段请求(
            自身.在读['会话标识'],自身.在读['消息标识'],自身.计划.序号,
            自身.计划.音色,段.起点,段.终点,
        )
        try:
            帧表=自身.收帧(自身.读服务().合成(请求))
            自身.音频={
                '序号':自身.下一段,
                '地址':波形工具.波形地址(帧表,自身.计划.采样率),
                '到点':自身.一段播完,
            }
        except Exception as 错误:
            自身.结束(自身.说明(错误))
            return
        自身.在读={'会话标识':自身.在读['会话标识'],'消息标识':自身.在读['消息标识'],'阶段':'playing'}
        自身.发出()

    def 一段播完(自身,事件:object=None):
        '浏览器把这一段播完了，接着取下一段'
        if 自身.在读 is None:
            return
        自身.下一段=自身.下一段+1
        自身.播下一段()

    def 结束(自身,说明:str|None):
        '一次朗读收尾。说明为 None 是正常读完'
        会话标识=None
        if 自身.在读 is not None:
            会话标识=自身.在读['会话标识']
        自身.在读=None
        自身.计划=None
        自身.下一段=0
        自身.音频=None
        if 说明 is not None:
            自身.落提示(会话标识,说明)
        自身.发出()

    def 收帧(自身,帧流:object)->list:
        '把合成流里的一帧帧 base64 解成字节'
        帧表=[]
        for 帧 in 帧流:
            帧表.append(自身.解帧(帧))
        return 帧表

    @staticmethod
    def 解帧(帧:object)->bytes:
        '一帧的 base64 还原成字节'
        return base64.b64decode(帧.pcm基64)

    def 采样率(自身)->int:
        '试听用宿主报的采样率；没有可用提供方时试听无从开始'
        合成=自身.朗读状态.读().合成
        if 合成 is None:
            raise 朗读界面错误('试听需要宿主提供采样率，但现在没有可用提供方')
        return 合成.采样率

    def 说明(自身,错误:object)->str:
        '把一次失败收成给人看的一句。宿主把分类码写在 details 里'
        分类=None
        详情=getattr(错误,'details',None)
        if isinstance(详情,dict):
            分类=详情.get('code')
        if 分类=='rate-limited':
            return '语音合成请求过于频繁，稍后再点朗读按钮可继续'
        if 分类=='service-unavailable':
            return '语音合成服务暂时不可用，稍后再点朗读按钮可继续'
        if 分类=='timeout':
            return '语音合成超时，再点朗读按钮可继续'
        if 分类=='service-error':
            return '语音合成出错，再点朗读按钮可继续'
        if 分类=='sign-in-required':
            return '朗读需要登录 DeepSeek 账号或配置 API Key'
        if 分类=='api-key-invalid':
            return 'DeepSeek API Key 无效，请在模型设置中更换'
        if 分类=='quota-exceeded':
            return 'DeepSeek 账户余额不足，无法继续朗读'
        if 分类=='text-rejected':
            return '这段内容无法朗读'
        if getattr(错误,'code',None)=='readAloud/message-not-found':
            return '这条回复已经不在会话里'
        if getattr(错误,'code',None)=='readAloud/stale-plan':
            return '这条回复已变化，请重新朗读'
        return '朗读中断，再次点击朗读按钮可继续'

    def 试听说明(自身,错误:object)->str:
        '试听失败只分两类：凭证问题与一般不可用'
        分类=None
        详情=getattr(错误,'details',None)
        if isinstance(详情,dict):
            分类=详情.get('code')
        if 分类=='sign-in-required' or 分类=='api-key-invalid' or 分类=='quota-exceeded':
            return '试听失败，请检查 DeepSeek 账号登录、API Key 或账户余额'
        return '试听失败，语音合成服务暂时不可用'

    def 落提示(自身,会话标识:str|None,说明:str):
        '记一条新提示，顶掉同一会话的旧提示'
        自身.序号=自身.序号+1
        自身.提示={'会话标识':会话标识,'序号':自身.序号,'文字':说明}

    def 落试听提示(自身,说明:str):
        '试听提示不绑会话'
        自身.序号=自身.序号+1
        自身.试听提示={'会话标识':None,'序号':自身.序号,'文字':说明}

    def 发出(自身):
        '广播一次，让订阅这份状态的界面重画'
        自身.上下文.广播(朗读变了)
