from odoo import models, fields,api

class StudyCourse(models.Model):
    _name = 'study.course'
    _description = 'Academic Course Specification'

    title = fields.Char(string="Course Title", required=True)
    code = fields.Char(string="Course Code", required=True)
    duration = fields.Float(string="Estimated Duration (Hours)", default=10.0)
    
    difficulty = fields.Selection([
        ('easy', 'Easy / Foundation'),
        ('medium', 'Medium / Core'),
        ('hard', 'Hard / Advanced')
    ], string="Difficulty Level", default='medium')

    category = fields.Selection([
        ('tech', 'Technology & Development'),
        ('business', 'Business & Management'),
        ('science', 'Science & Engineering'),
        ('arts', 'Arts & Humanities')
    ], string="Category", default='tech')

    student_ids = fields.Many2many('study.student', string="Enrolled Students")
    total_logged_hours = fields.Float(string="Total Logged Hours", compute="_compute_course_progress")
    progress_percentage = fields.Float(string="Course Progress (%)", compute="_compute_course_progress")
    
    
    @api.depends('duration')
    def _compute_course_progress(self):
        for course in self:
            sessions = self.env['study.session'].search([
                
                ('course_id', '=', course.id),
                ('state', 'in', ['approved', 'locked'])
            ])
            
            total = sum(sessions.mapped('time_spent'))
            course.total_logged_hours = total
            
            if course.duration >0:
                calc_progress = (total / course.duration) * 100
                course.progress_percentage = min(calc_progress, 100.0)
            else:
                course.progress_percentage = 0.0