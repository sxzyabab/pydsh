'ui-settings 命名空间的用户字段'
from ...依赖.schemastery import 布尔字段

__all__=['开发者工具命名空间','开发者工具设置字段']

开发者工具命名空间='ui-settings'#开发界面与 HTML 预览的设置命名空间
开发者工具设置字段={'enabled':布尔字段(默认值=True)}#新安装和缺值时打开完整界面
