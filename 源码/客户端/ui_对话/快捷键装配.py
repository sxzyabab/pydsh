'固定快捷键登记：发送、换行、互补方式、命令菜单、引用菜单与停止'
from __future__ import annotations
lazy from .输入.停止快捷键 import 停止快捷键装配

__all__=['快捷键面']

class 快捷键面:
    '把会话界面的固定输入登记到快捷键服务'

    def 装快捷键(自身,范围:object):
        '登记固定输入，并把停止序列接到当前回合'
        def 发送标签()->str:
            '发送消息的显示名'
            return '发送消息'
        def 换行标签()->str:
            '换行的显示名'
            return '换行'
        def 互补方式标签()->str:
            '互补 Queue／Steer 方式的显示名'
            return '使用互补的 Queue／Steer 方式'
        def 命令菜单标签()->str:
            '打开命令菜单的显示名'
            return '打开命令菜单'
        def 引用菜单标签()->str:
            '打开引用菜单的显示名'
            return '打开引用菜单'
        固定=[
            {'id':'fixed.send','label':发送标签,'keys':['Enter'],'bindings':[{'code':'Enter','modifiers':[]}],'group':'input'},
            {'id':'fixed.newline','label':换行标签,'keys':范围.shortcuts.describeBinding({'code':'Enter','modifiers':['shift']})['keys'],'bindings':[{'code':'Enter','modifiers':['shift']}],'group':'input'},
            {'id':'fixed.complementary','label':互补方式标签,'keys':范围.shortcuts.describeBinding({'code':'Enter','modifiers':['primary']})['keys'],'bindings':[{'code':'Enter','modifiers':['control']},{'code':'Enter','modifiers':['meta']}],'group':'input'},
            {'id':'fixed.slash','label':命令菜单标签,'keys':['/'],'bindings':[{'code':'Slash','modifiers':[]}],'group':'input'},
            {'id':'fixed.mention','label':引用菜单标签,'keys':['@'],'bindings':[{'code':'Digit2','modifiers':['shift']}],'group':'input'},
        ]
        for 命令 in 固定:
            def 挂(命令:dict=命令)->object:
                '登记这一条固定命令'
                return 范围.shortcuts.registerFixed(命令)
            范围.effect(挂,'ui-conversation: '+命令['id'])
        def 挂停止():
            '把 Escape 序列接到停止'
            def 取界面绑定(绑定:object)->object:
                '会话绑定换成界面绑定'
                return 自身.界面.binding(绑定)
            return 停止快捷键装配.安装(范围.shortcuts,自身.会话面,取界面绑定,自身.上下文.uiSession,自身.停止)
        范围.effect(挂停止,'ui-conversation: fixed stop input')
        def 挂停止参照():
            '发布停止快捷键的显示键'
            def 停止标签()->str:
                '停止生成的显示名'
                return '停止生成'
            命令={'id':'response.stop','label':停止标签,'keys':['Esc','Esc'],'bindings':[{'code':'Escape','modifiers':[]}],'group':'input'}
            拆=范围.shortcuts.registerFixed(命令)
            自身.停止快捷存储.设(命令['keys'])
            def 拆参照():
                '清空显示键并拆登记'
                自身.停止快捷存储.设([])
                拆()
            return 拆参照
        范围.effect(挂停止参照,'ui-conversation: fixed stop reference')
