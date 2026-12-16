__all__=['账号菜单动作']

class 账号菜单动作:
    '登录框与退出确认'
    def 关登录(自身):
        '关掉登录框'
        属性=自身.属性
        显示=属性['账号操作'].显示登录
        if 显示 is not None:
            显示(False)

    def 改用密钥(自身):
        '关掉登录框并打开官方密钥引导'
        自身.关登录()
        打开=自身.属性.get('openOnboarding')
        if 打开 is not None:
            打开('deepseek-official')

    def 关退出(自身):
        '关掉退出确认'
        自身.退出影响=None
        自身.刷新()

    def 请求退出(自身):
        '先问有没有正在用这个账号的任务'
        自身.忙=True
        自身.刷新()
        try:
            自身.退出影响=自身.属性['账号操作'].有运行任务()
            自身.打开=False
        except Exception:
            自身.退出影响='unknown'
            自身.打开=False
        finally:
            自身.忙=False
            自身.刷新()
