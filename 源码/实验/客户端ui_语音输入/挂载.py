'实验 speech Remote 和浏览器界面'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .语音输入 import 语音输入
from .音频 import 录制
from .麦克风设备 import 麦克风设备存储
from .就绪度 import 就绪度存储,观察就绪度
from .语音准备工作 import 语音准备工作
from .语音输入安装提示 import 语音输入安装提示
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .麦克风设备 import 麦克风设备
    from ...实验.api_语音转写 import 控制器转写请求

__all__=['挂载语音输入','登记界面']

组合包名='@deepseek-ai/dsh-experimental-voice-input-bundle'#详情和激活槽的键


def 登记界面(上下文:上下文):
    '登记共享就绪度和三个槽'
    #在途采集和两份共享状态跟插件寿命走
    录制表=set()
    麦克风=麦克风设备存储(上下文)
    就绪=就绪度存储(上下文)
    上下文.副作用(观察就绪度(上下文,就绪))#插件卸载时拆

    def 拆全部录制():
        '拆除全部未结束的采集'
        for 这一条 in list(录制表):#拷贝，拆除时会改表
            这一条.拆除()
    上下文.副作用(拆全部录制)

    def 开设置():
        '打开语音组合包详情，不启动准备'
        上下文.pluginNavigation.openBundle(组合包名)

    def 选择麦克风(设备:麦克风设备):
        '记住预览和后续录音要用的浏览器设备'
        麦克风.设置(设备)

    def 建一条录制(窗口:object)->录制:
        '一次由插件寿命拥有的麦克风操作'
        快照=麦克风.读快照()
        标识=''#空标识跟随系统输入
        if isinstance(快照.标识,str):
            标识=快照.标识
        盒={'项':None}#拆除回调要指到这一条

        def 丢掉():
            '从在途表删除'
            录制表.discard(盒['项'])

        这一条=录制(窗口,丢掉,标识)
        盒['项']=这一条
        录制表.add(这一条)#插件卸载时一起拆
        return 这一条

    def 转写(请求:控制器转写请求,信号:object=None)->object:
        '把录音交给 speechController.transcribe，等结算后返回识别结果'
        return 上下文.speechController.转写(请求)

    def 配置(补丁:object)->object:
        '写入识别偏好'
        return 上下文.speechController.配置选择(补丁)

    def 准备(提供方标识:object,选项:object=None)->object:
        '启动或加入宿主准备'
        return 上下文.speechController.准备(提供方标识,选项)

    def 取消准备(提供方标识:object)->object:
        '显式取消准备'
        return 上下文.speechController.取消准备(提供方标识)

    #三个槽注入同一份动作
    动作={
        'openSettings':开设置,
        '就绪':就绪,
        '麦克风设备':麦克风,
        'selectMicrophone':选择麦克风,
        'createRecording':建一条录制,
        'transcribe':转写,
        'configure':配置,
        'prepare':准备,
        'cancelPreparation':取消准备,
    }

    def 依赖动作(*位置参数:object)->dict:
        '注入动作表'
        return 动作

    #输入栏、详情和首次启用各登记一个槽
    #输入栏、详情和首次启用各登记一个槽
    def 挂活动()->object:
        '输入栏上的麦克风'
        return 上下文.slots.register({
            'name':'conversation.input.activity',#槽名保持英文
            'inject':依赖动作,
        },语音输入)

    上下文.slots.inject('conversation.input.activity',挂活动)#等槽声明

    def 挂配置()->object:
        '组合包详情里的准备和偏好'
        return 上下文.slots.register({
            'name':'plugins.bundle.config',#槽名保持英文
            'key':组合包名,
            'inject':依赖动作,
        },语音准备工作)

    上下文.slots.inject('plugins.bundle.config',挂配置)#等槽声明

    def 挂激活()->object:
        '首次启用时的安装引导'
        return 上下文.slots.register({
            'name':'plugins.bundle.activation',#槽名保持英文
            'key':组合包名,
            'inject':依赖动作,
        },语音输入安装提示)

    上下文.slots.inject('plugins.bundle.activation',挂激活)#等槽声明


def 挂载语音输入(上下文:上下文,贡献:object=None):
    '登记语音界面。识别走同一上下文上的 speechController'
    登记界面(上下文)#槽位随本纤程卸下
    return None
