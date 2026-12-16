'会话绑定的词汇。记录 type、action、url 保持英文'
__all__=['绑定记录','来源','动作','网址来源']

绑定记录='plugin:forge-session/binding'#插件记录类型
来源=('created','referenced','discovered','tracked')#绑定是怎么来的
动作=('track','dismiss','discover','reference')#绑定记录的 action
网址来源=('created','referenced')#命令输出里的网址算创建还是引用
