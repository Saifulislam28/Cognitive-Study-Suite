from odoo import models,api,fields,_ 

class StudyStudent(models.Model):
    _name = 'study.student'
    _description = 'Student Cognitive Profile'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    user_id = fields.Many2one('res.users', string="Related User Account", tracking=True)
    name = fields.Char(string="Student Name",required=True, tracking=True)
    attendance_secret_code = fields.Char(string="Personal Attendance Passcode", required=False, tracking=True, default="STUDENT123")
    focus_hours = fields.Float(string="Weekly Target Focus Hours",compute="_compute_student_analytics",tracking=True,store=True)
    productivity_score = fields.Integer(string="Productivity Score",default=100, tracking=True,store=True,compute="_compute_student_analytics")
    skill_level = fields.Selection([
        
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('expert', 'Expert'),
    ], string="Skill Level",default="beginner", tracking=True)
    
    learning_style =  fields.Selection([
        ('visual', 'Visual (Videos/Diagrams)'),
        ('auditory', 'Auditory (Lectures/Podcasts)'),
        ('kinesthetic', 'Kinesthetic (Hands-on Practice)'),
    ], string="Learning Style", default='visual')
    
    batch_id = fields.Many2one('study.batch', string='Assigned Batch')
    course_ids = fields.Many2many('study.course', string="Enrolled Courses")
    session_ids = fields.One2many('study.session', 'student_id', string="Study Sessions")
    goal_ids = fields.One2many('study.goal', 'student_id', string="Learning Goals")
    academic_status = fields.Selection([
        
        ('elite', 'Elite Scholar'),
        ('consistent', 'Consistent Builder'),
        ('critical', 'Critical Review Required'),
    ],string="Academic Status",compute="_compute_academic_status", store=True,tracking=True)
    
    is_burned_out = fields.Boolean(string="Burnout Warning Status",compute="_compute_burnout_status",store=True)
    
    kpi_total_hours = fields.Float(string="Total Hours Logged", compute="_compute_student_kpis")
    kpi_active_goals = fields.Integer(string="Active Goals", compute="_compute_student_kpis")
    kpi_productivity = fields.Selection([
        ('low', 'Needs Focus 📉'),
        ('good', 'Steady Progress ⚡'),
        ('high', 'Super Productive 🚀')
    ], string="Productivity Level", compute="_compute_student_kpis")
    
    @api.depends('session_ids.time_spent', 'session_ids.score', 'session_ids.state')
    def _compute_student_analytics(self):
        for student in self:
            valid_sessions = student.session_ids.filtered(lambda s: s.state in ['submitted', 'approved', 'locked'])
            if valid_sessions:
                total_hours = sum(valid_sessions.mapped('time_spent'))
                total_scores = sum(valid_sessions.mapped('score'))
                avg_score = total_scores / len(valid_sessions)
                
                student.focus_hours = total_hours
                student.productivity_score = round(avg_score)
            else:
                student.focus_hours = 0.0
                student.productivity_score = 100            
    
    @api.depends('productivity_score')
    def _compute_academic_status(self):
        for rec in self:
            if rec.productivity_score > 80:
                rec.academic_status = 'elite'
            elif 50 <= rec.productivity_score <= 80:
                rec.academic_status = 'consistent'
            else:
                rec.academic_status = 'critical'
                
    
    @api.depends('productivity_score', 'focus_hours')
    def _compute_burnout_status(self):
        for rec in self:
            if rec.productivity_score < 40 or rec.focus_hours > 40.0:
                rec.is_burned_out = True
            else:
                rec.is_burned_out = False
    
    def _compute_student_kpis(self):
        for student in self:
            sessions = self.env['study.session'].search([
                
                ('student_id','=', student.id),
                ('state', 'in', ['approved', 'locked'])
            ])
            student.kpi_total_hours = sum(sessions.mapped('time_spent'))
            
            active_goals = self.env['study.goal'].search([
                
                ('student_id','=', student.id),
                ('state', 'in', 'in_progress')
            ])
            
            student.kpi_active_goals = active_goals
            
            if student.kpi_total_hours < 5.0:
                student.kpi_productivity = 'low'
            elif 5.0 <= student.kpi_total_hours <= 15.0:
                student.kpi_productivity = 'good'
            else:
                student.kpi_productivity = 'high'