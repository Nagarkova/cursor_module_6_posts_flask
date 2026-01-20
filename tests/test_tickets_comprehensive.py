"""
Comprehensive tests for ticket endpoints
Testing success cases, failure cases, edge cases, and boundary conditions
"""
import pytest
from models import Ticket, User, TicketComment
from datetime import datetime


class TestTicketsComprehensive:
    """Comprehensive ticket endpoint tests"""
    
    # Success Cases
    def test_create_ticket_minimal_fields(self, client, auth_headers):
        """Test creating ticket with only required fields"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test Subject',
                'description': 'This is a test description for the ticket'
            }
        )
        assert response.status_code == 201
        assert response.json['ticket']['subject'] == 'Test Subject'
        assert response.json['ticket']['priority'] == 'Medium'  # Default
        assert response.json['ticket']['status'] == 'Open'
    
    def test_create_ticket_all_fields(self, client, auth_headers):
        """Test creating ticket with all fields"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Full Ticket',
                'description': 'This is a full ticket description with all fields',
                'priority': 'High',
                'category': 'Technical'
            }
        )
        assert response.status_code == 201
        assert response.json['ticket']['priority'] == 'High'
        assert response.json['ticket']['category'] == 'Technical'
    
    def test_get_tickets_as_user(self, client, auth_headers, test_ticket):
        """Test user can see their own tickets"""
        response = client.get('/api/tickets', headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json['tickets']) >= 1
    
    def test_get_tickets_as_agent(self, client, agent_headers, test_ticket):
        """Test agent can see all tickets"""
        response = client.get('/api/tickets', headers=agent_headers)
        assert response.status_code == 200
        assert len(response.json['tickets']) >= 1
    
    def test_update_ticket_status_valid_transition(self, client, auth_headers, test_ticket):
        """Test valid status transition"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/status',
            headers=auth_headers,
            json={'status': 'In Progress'}
        )
        assert response.status_code == 200
        assert response.json['ticket']['status'] == 'In Progress'
    
    def test_assign_ticket_to_agent(self, client, agent_headers, test_ticket, test_agent):
        """Test assigning ticket to agent"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/assign',
            headers=agent_headers,
            json={'assigned_agent_id': test_agent.id}
        )
        assert response.status_code == 200
        assert response.json['ticket']['assigned_agent_id'] == test_agent.id
    
    def test_add_comment_to_ticket(self, client, auth_headers, test_ticket):
        """Test adding comment to ticket"""
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=auth_headers,
            json={'content': 'This is a test comment'}
        )
        assert response.status_code == 201
        assert response.json['comment']['content'] == 'This is a test comment'
    
    # Failure Cases
    def test_create_ticket_missing_subject(self, client, auth_headers):
        """Test creating ticket without subject"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={'description': 'Description without subject'}
        )
        assert response.status_code == 400
    
    def test_create_ticket_missing_description(self, client, auth_headers):
        """Test creating ticket without description"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={'subject': 'Subject without description'}
        )
        assert response.status_code == 400
    
    def test_create_ticket_invalid_priority(self, client, auth_headers):
        """Test creating ticket with invalid priority"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test',
                'description': 'Description',
                'priority': 'InvalidPriority'
            }
        )
        assert response.status_code == 400
    
    def test_create_ticket_invalid_category(self, client, auth_headers):
        """Test creating ticket with invalid category"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test',
                'description': 'Description',
                'category': 'InvalidCategory'
            }
        )
        assert response.status_code == 400
    
    def test_update_status_invalid_transition(self, client, auth_headers, test_ticket):
        """Test invalid status transition"""
        # Try to go from Open directly to Resolved (invalid)
        response = client.patch(f'/api/tickets/{test_ticket.id}/status',
            headers=auth_headers,
            json={'status': 'Resolved'}
        )
        assert response.status_code == 400
    
    def test_assign_ticket_to_non_agent(self, client, agent_headers, test_ticket, test_user):
        """Test assigning ticket to non-agent user"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/assign',
            headers=agent_headers,
            json={'assigned_agent_id': test_user.id}  # Regular user, not agent
        )
        assert response.status_code == 400
    
    def test_user_cannot_assign_ticket(self, client, auth_headers, test_ticket, test_agent):
        """Test regular user cannot assign tickets"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/assign',
            headers=auth_headers,
            json={'assigned_agent_id': test_agent.id}
        )
        assert response.status_code == 403
    
    def test_user_cannot_change_priority(self, client, auth_headers, test_ticket):
        """Test regular user cannot change priority"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/priority',
            headers=auth_headers,
            json={'priority': 'High'}
        )
        assert response.status_code == 403
    
    def test_user_cannot_view_other_users_tickets(self, client, test_user2, test_ticket, db_session):
        """Test user cannot view other user's tickets"""
        # Login as different user
        login_response = client.post('/api/auth/login', json={
            'email': 'test2@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get(f'/api/tickets/{test_ticket.id}', headers=headers)
        assert response.status_code == 403
    
    # Edge Cases - Boundary Conditions
    def test_create_ticket_subject_min_length(self, client, auth_headers):
        """Test creating ticket with minimum subject length (3 chars)"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'ABC',  # Minimum length
                'description': 'This is a sufficient description for testing'
            }
        )
        assert response.status_code == 201
    
    def test_create_ticket_subject_max_length(self, client, auth_headers):
        """Test creating ticket with maximum subject length (200 chars)"""
        long_subject = 'A' * 200
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': long_subject,
                'description': 'This is a sufficient description'
            }
        )
        assert response.status_code == 201
    
    def test_create_ticket_subject_exceeds_max(self, client, auth_headers):
        """Test creating ticket with subject exceeding max length"""
        long_subject = 'A' * 201  # Exceeds 200 char limit
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': long_subject,
                'description': 'This is a sufficient description'
            }
        )
        assert response.status_code == 400
    
    def test_create_ticket_description_min_length(self, client, auth_headers):
        """Test creating ticket with minimum description length (10 chars)"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test Subject',
                'description': '1234567890'  # Exactly 10 chars
            }
        )
        assert response.status_code == 201
    
    def test_create_ticket_description_too_short(self, client, auth_headers):
        """Test creating ticket with description too short"""
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test Subject',
                'description': '123456789'  # Only 9 chars (< 10)
            }
        )
        assert response.status_code == 400
    
    def test_create_ticket_description_max_length(self, client, auth_headers):
        """Test creating ticket with maximum description length (5000 chars)"""
        long_description = 'A' * 5000
        response = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Test Subject',
                'description': long_description
            }
        )
        assert response.status_code == 201
    
    def test_ticket_number_generation_unique(self, client, auth_headers):
        """Test that ticket numbers are unique"""
        response1 = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Ticket 1',
                'description': 'Description 1'
            }
        )
        response2 = client.post('/api/tickets',
            headers=auth_headers,
            json={
                'subject': 'Ticket 2',
                'description': 'Description 2'
            }
        )
        assert response1.status_code == 201
        assert response2.status_code == 201
        assert response1.json['ticket']['ticket_number'] != response2.json['ticket']['ticket_number']
    
    # Edge Cases - Status Transitions
    def test_status_transition_open_to_in_progress(self, client, auth_headers, test_ticket):
        """Test status transition: Open -> In Progress"""
        response = client.patch(f'/api/tickets/{test_ticket.id}/status',
            headers=auth_headers,
            json={'status': 'In Progress'}
        )
        assert response.status_code == 200
        assert response.json['ticket']['status'] == 'In Progress'
    
    def test_status_transition_in_progress_to_resolved(self, client, auth_headers, test_ticket_assigned):
        """Test status transition: In Progress -> Resolved"""
        response = client.patch(f'/api/tickets/{test_ticket_assigned.id}/status',
            headers=auth_headers,
            json={'status': 'Resolved'}
        )
        assert response.status_code == 200
        assert response.json['ticket']['status'] == 'Resolved'
        assert response.json['ticket']['resolved_at'] is not None
    
    def test_status_transition_resolved_to_closed(self, client, auth_headers, db_session, test_user):
        """Test status transition: Resolved -> Closed"""
        ticket = Ticket(
            ticket_number='TKT-TEST-001',
            subject='Test',
            description='Test description',
            status='Resolved',
            creator_id=test_user.id
        )
        db_session.add(ticket)
        db_session.commit()
        
        response = client.patch(f'/api/tickets/{ticket.id}/status',
            headers=auth_headers,
            json={'status': 'Closed'}
        )
        assert response.status_code == 200
        assert response.json['ticket']['status'] == 'Closed'
    
    # Edge Cases - Comments
    def test_add_comment_min_length(self, client, auth_headers, test_ticket):
        """Test adding comment with minimum length"""
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=auth_headers,
            json={'content': 'A'}  # Minimum length
        )
        assert response.status_code == 201
    
    def test_add_comment_max_length(self, client, auth_headers, test_ticket):
        """Test adding comment with maximum length (2000 chars)"""
        long_comment = 'A' * 2000
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=auth_headers,
            json={'content': long_comment}
        )
        assert response.status_code == 201
    
    def test_add_comment_exceeds_max(self, client, auth_headers, test_ticket):
        """Test adding comment exceeding max length"""
        long_comment = 'A' * 2001  # Exceeds 2000 char limit
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=auth_headers,
            json={'content': long_comment}
        )
        assert response.status_code == 400
    
    def test_add_internal_comment_as_user(self, client, auth_headers, test_ticket):
        """Test user cannot add internal comments"""
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=auth_headers,
            json={
                'content': 'Comment',
                'is_internal': True
            }
        )
        assert response.status_code == 403
    
    def test_add_internal_comment_as_agent(self, client, agent_headers, test_ticket):
        """Test agent can add internal comments"""
        response = client.post(f'/api/tickets/{test_ticket.id}/comments',
            headers=agent_headers,
            json={
                'content': 'Internal comment',
                'is_internal': True
            }
        )
        assert response.status_code == 201
        assert response.json['comment']['is_internal'] == True
    
    # Edge Cases - Pagination
    def test_tickets_pagination_first_page(self, client, db_session, test_user):
        """Test ticket pagination - first page"""
        # Create 25 tickets
        for i in range(25):
            ticket = Ticket(
                ticket_number=f'TKT-TEST-{i}',
                subject=f'Ticket {i}',
                description=f'Description {i}',
                creator_id=test_user.id
            )
            db_session.add(ticket)
        db_session.commit()
        
        login_response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get('/api/tickets?page=1&per_page=20', headers=headers)
        assert response.status_code == 200
        assert len(response.json['tickets']) == 20
    
    def test_tickets_pagination_last_page(self, client, db_session, test_user):
        """Test ticket pagination - last page"""
        # Create 25 tickets
        for i in range(25):
            ticket = Ticket(
                ticket_number=f'TKT-TEST-{i}',
                subject=f'Ticket {i}',
                description=f'Description {i}',
                creator_id=test_user.id
            )
            db_session.add(ticket)
        db_session.commit()
        
        login_response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get('/api/tickets?page=2&per_page=20', headers=headers)
        assert response.status_code == 200
        assert len(response.json['tickets']) == 5
    
    # Edge Cases - Filtering
    def test_filter_tickets_by_status(self, client, db_session, test_user):
        """Test filtering tickets by status"""
        ticket1 = Ticket(
            ticket_number='TKT-OPEN-001',
            subject='Open Ticket',
            description='Description',
            status='Open',
            creator_id=test_user.id
        )
        ticket2 = Ticket(
            ticket_number='TKT-CLOSED-001',
            subject='Closed Ticket',
            description='Description',
            status='Closed',
            creator_id=test_user.id
        )
        db_session.add_all([ticket1, ticket2])
        db_session.commit()
        
        login_response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get('/api/tickets?status=Open', headers=headers)
        assert response.status_code == 200
        assert all(t['status'] == 'Open' for t in response.json['tickets'])
    
    def test_filter_tickets_by_priority(self, client, db_session, test_user):
        """Test filtering tickets by priority"""
        ticket1 = Ticket(
            ticket_number='TKT-HIGH-001',
            subject='High Priority',
            description='Description',
            priority='High',
            creator_id=test_user.id
        )
        ticket2 = Ticket(
            ticket_number='TKT-LOW-001',
            subject='Low Priority',
            description='Description',
            priority='Low',
            creator_id=test_user.id
        )
        db_session.add_all([ticket1, ticket2])
        db_session.commit()
        
        login_response = client.post('/api/auth/login', json={
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        token = login_response.json['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        response = client.get('/api/tickets?priority=High', headers=headers)
        assert response.status_code == 200
        assert all(t['priority'] == 'High' for t in response.json['tickets'])
