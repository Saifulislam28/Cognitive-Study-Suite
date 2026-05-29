{
    'name': 'Cognitive Study Suite',
    'version': '1.0',
    'category': 'Education',
    'summary': 'Intelligent learning lifecycle management, dynamic course metrics, and automatic study habit tracking',
    'depends': [
        'base',
        'mail',
        'hr'
    ],
    'data': [
        
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'security/security_rules.xml',
        'wizard/sync_wizard_views.xml',  
        'wizard/batch_attendance_wizard_view.xml',
        'wizard/bulk_session_process_views.xml',
        'views/student_views.xml',
        'views/course_views.xml',
        'views/session_views.xml',
        'views/goal_views.xml',
        'views/attendance_views.xml',
        'views/menu.xml',
        'data/study_demo_data.xml',
        'data/study_cron_data.xml',  
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}