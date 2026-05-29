from odoo import models,fields,api,_
from odoo.exceptions import UserError

class BulkSessionProcessWizard(models.TransientModel):
    _name = 'bulk.session.process.wizard'
    _description = 'Mass Session Processing Factory'
    
    target_state = fields.Selection([
        ('draft', 'Reset to Draft'),
        ('approved', 'Approve Sessions'),
        ('locked', 'Lock Permanently')
    ], string="Action to Execute", required=True, default='approved')

    bulk_notes = fields.Text(string="Mass Evaluation Comments / Remarks")
    
    selected_session_count = fields.Integer(string="Selected Records", compute="_compute_selected_count")
    
    @api.depends('target_state')
    def _compute_selected_count(self):
        for wizard in self:
            active_ids = self.env.context.get('active_ids', [])
            wizard.selected_session_count = len(active_ids)
    
    def action_execute_bulk_processing(self):
        self.ensure_one()
        
        active_ids = self.env.context.get('active_ids', [])
        
        if not active_ids:
            raise UserError(_("No sessions were selected! Please go back and select records using checkboxes."))
        
        sessions_to_process = self.env['study.session'].browse(active_ids)
        
        processed_count = 0
        
        for session in sessions_to_process:
            update_data = {'state': self.target_state}
            
            if self.bulk_notes:
                existing_notes = session.note or ""
                update_data['notes'] = f"{existing_notes}\n[Bulk Update]: {self.bulk_notes}"        
            
            session.write(update_data)
            
            session.message_post(body=_(
                "🚀 <b>Bulk Action Executed:</b> Status forcefully mutated to <b>%s</b> via Bulk Factory Engine."
            ) % self.target_state.upper())
            
            processed_count += 1
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Bulk Execution Successful'),
                'message': _('Successfully optimized and processed %s study sessions in batch mode!') % processed_count,
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'},
            }
        }
        