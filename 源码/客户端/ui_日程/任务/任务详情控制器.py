'任务详情页的草稿、页签和删除确认状态。列表页和右栏任务页共用'
__all__=['任务详情控制器']

class 任务详情控制器:
    '列表页和任务页共用的草稿、页签和删除确认'
    def __init__(自身):
        '一开始没有选中的任务'
        自身.草稿=None
        自身.页签='rule'
        自身.确认标识=None
        自身.上次=None
        自身.元素标识='dsh-schedule-detail-0'
        自身.序号=0

    def 设确认(自身,标识):
        '打开或关掉删除确认'
        自身.确认标识=标识

    def 设页(自身,页签):
        '规则或运行记录'
        自身.页签=页签

    def 设草稿(自身,任务):
        '保存进行中时留下这一条，避免目录刷新把它卸掉'
        自身.草稿=任务

    def 快照(自身,注入,目录,任务标识):
        '换任务就清草稿。记录没了但草稿还在就继续显示'
        if 任务标识!=自身.上次:
            自身.草稿=None
            自身.页签='rule'
            自身.确认标识=None
            自身.上次=任务标识
            自身.序号=自身.序号+1
            自身.元素标识='dsh-schedule-detail-'+str(自身.序号)
        记录=None
        if 任务标识 is not None:
            for 项 in 目录.get('records') or []:
                if 项.get('id')==任务标识:
                    记录=项
                    break
        任务=记录
        if 任务 is None and isinstance(自身.草稿,dict) and 自身.草稿.get('id')==任务标识:
            任务=自身.草稿
        属性=dict(注入)
        属性['status']=目录.get('status')
        属性['deleting']=目录.get('deleting') or []
        属性['id']=自身.元素标识
        属性['onEditState']=自身.设草稿
        属性['tab']=自身.页签
        属性['onTabChange']=自身.设页
        属性['confirmId']=自身.确认标识
        属性['onConfirm']=自身.设确认
        return {'record':记录,'task':任务,'id':自身.元素标识,'confirmId':自身.确认标识,'setConfirmId':自身.设确认,'setTab':自身.设页,'props':属性}
