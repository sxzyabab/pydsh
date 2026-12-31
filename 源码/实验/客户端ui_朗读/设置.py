'''组合包详情里的朗读设置：音色选择与试听，以及计费、语种与文档链接。

这一段只说宿主已经报出来的事实，不猜凭证状态。
'''
from __future__ import annotations
lazy from pywebbridge.元素 import a,div,label,option,p,select,span
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 吐司,吐司样式表
lazy from ...客户端.ui_基础界面组件 import 描边图标工具
lazy from .音 import 朗读音
lazy from .控件 import 控件工具,警告路径
lazy from .状态 import 朗读变了,可读状态,提示保持毫秒
lazy from .样式_朗读 import 样式模块,所有样式 as 朗读样式表

__all__=['朗读设置']

音色名=frozendict({
    'stella':'海星（女声）',
    'tide':'暗潮（男声）',
})#界面认识的音色；不认识的按原标识显示
所有样式=(*朗读样式表,*吐司样式表)


class 朗读设置(组件):
    '音色偏好、试听与两段对外说明。试听态与失败提示都读阅读器那一份'
    __样式表__=所有样式
    必需份额=('阅读器','朗读状态')
    __监听事件__=(朗读变了,)

    def 渲染(自身)->object:
        '宿主有音色就画选择与试听；缺凭证或不可用时只画一行说明'
        状态=自身.属性['朗读状态'].读()
        子=[]
        if 状态.状态=='sign-in-required':
            子.append(p({'class':'status','data-dsh-css':样式模块,'role':'status'},
                span({},'登录 DeepSeek 账号或配置 API Key 后，回复下方会显示朗读按钮')))
        elif 状态.状态=='unavailable':
            子.append(p({'class':'status','data-dsh-css':样式模块,'role':'status'},
                span({},'语音合成服务尚未就绪，暂时无法朗读')))
        合成=状态.合成
        if 合成 is not None:
            子.append(自身.音色行(合成,状态.状态))
        子.append(p({'class':'billing','data-dsh-css':样式模块},
            span({},'朗读使用 DeepSeek 云端语音合成，按提交合成的字符计费，由 DeepSeek 账号或 API Key 支付。回复按段提交，停止朗读后不再提交后面的段落。'),
            span({},'朗读支持普通话、粤语、英语、日语、韩语、马来语、阿拉伯语、印尼语、泰语和越南语，按回复的文字自动识别语种。'),
            a({
                'class':'link','data-dsh-css':样式模块,
                'href':'https://api-docs.deepseek.com/zh-cn/guides/tts',
                'target':'_blank','rel':'noopener noreferrer',
            },'语音合成指南'),
        ))
        提示=自身.属性['阅读器'].读试听提示()
        if 提示 is not None:
            坑=自身.取坑('试听提示'+str(提示['序号']))
            if 坑 is not None:
                子.append(坑)
        音频=自身.属性['阅读器'].读试听音频()
        if 音频 is not None:
            坑=自身.取坑('试听音频'+str(音频['序号']))
            if 坑 is not None:
                子.append(坑)
        return div({'class':'settings','data-dsh-css':样式模块},*子)

    def 音色行(自身,合成:object,状态:str)->object:
        '一个下拉、一颗试听钮'
        换属性={'id':'read-aloud-voice','已变更时':自身.改音色}
        if 状态!=可读状态:
            换属性['disabled']=True
        项列=[]
        for 音色 in 合成.音色:
            项属性={'value':音色}
            if 音色==合成.当前音色:
                项属性['selected']=True
            项列.append(option(项属性,音色名.get(音色,音色)))
        阶段=None
        试听=自身.属性['阅读器'].读试听()
        if 试听 is not None and 试听['音色']==合成.当前音色:
            阶段=试听['阶段']
        return div({'class':'voice','data-dsh-css':样式模块},
            label({'htmlFor':'read-aloud-voice'},'音色'),
            select(换属性,*项列),
            控件工具.描述控件(阶段,'试听','停止试听',自身.试听,状态!=可读状态),
        )

    def 改音色(自身,事件:object=None):
        '选一个音色就存一次；宿主拒绝时阅读器落一条提示'
        目标=getattr(事件,'target',None)
        if 目标 is None:
            return
        自身.属性['阅读器'].保存音色(目标.value)

    def 试听(自身,事件:object=None):
        '试听当前保存的音色，句子用中文那句'
        合成=自身.属性['朗读状态'].读().get('synthesis')
        if 合成 is None:
            return
        自身.属性['阅读器'].试听(合成.当前音色,'zh')

    def 子组件(自身)->tuple:
        '试听那一段音频与失败吐司。序号换代就换一条新的'
        阅读器=自身.属性['阅读器']
        声明=[]
        音频=阅读器.读试听音频()
        if 音频 is not None:
            声明.append(('试听音频'+str(音频['序号']),朗读音,{
                '地址':音频['地址'],'到点':音频['到点'],
            }))
        提示=阅读器.读试听提示()
        if 提示 is None:
            return tuple(声明)
        序号=提示['序号']

        def 退役(_事件:object=None):
            '这一条已经让人看见了'
            阅读器.退役试听提示(序号)

        声明.append(('试听提示'+str(序号),吐司,{
            'text':提示['文字'],
            'icon':描边图标工具.描边图标({},'0 0 16 16',list(警告路径)),
            'holdMs':提示保持毫秒,
            'onDone':退役,
        }))
        return tuple(声明)
