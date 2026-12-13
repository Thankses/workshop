-- Dry run only. Counts who would receive the 14 Dec to 9 Jan email.
-- Does not change the workshop, the seats, or send any message.
\echo 'DRY RUN: no updates and no emails'

SELECT r.status,
       r.attendee_name,
       r.email,
       r.seat_number,
       r.amount_paise,
       r.plan,
       w.slug,
       w.starts_at AT TIME ZONE 'Asia/Kolkata' AS starts_ist
FROM registrations r
JOIN workshops w ON w.id = r.workshop_id
WHERE r.status IN ('pending', 'paid')
ORDER BY r.seat_number;

SELECT count(*) FILTER (WHERE status = 'paid') AS paid_attendees,
       count(*) FILTER (WHERE status = 'pending') AS pending_attendees
FROM registrations;

SELECT count(*) AS email_logs FROM email_logs;
SELECT count(*) AS notifications FROM notifications;
