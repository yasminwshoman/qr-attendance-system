Feature: QR attendance rules

  Scenario: A valid QR check-in succeeds
    Given a controllable attendance session with an enrolled student
    When the enrolled student submits a valid QR token
    Then the student is marked present

  Scenario: A QR token expires between seconds 29 and 30
    Given a controllable attendance session with an enrolled student
    And a QR token issued at session start
    When the clock advances 29 seconds
    And the token is validated
    Then the token is accepted
    When the clock advances 1 second
    And the token is validated
    Then the QR token is rejected as expired

  Scenario: Check-in is rejected at the ten-minute deadline
    Given a controllable attendance session with an enrolled student
    When the clock advances 599 seconds
    And the enrolled student submits a valid QR token
    Then the student is marked present
    When the clock advances 1 second
    And the enrolled student submits a valid QR token
    Then the attendance window is rejected

  Scenario: A duplicate check-in is rejected
    Given a controllable attendance session with an enrolled student
    When the enrolled student submits a valid QR token
    And the enrolled student submits a valid QR token again
    Then the duplicate check-in is rejected

  Scenario: A student not enrolled is rejected
    Given a controllable attendance session with an unenrolled student
    When the unenrolled student submits a valid QR token
    Then the unenrolled student is rejected

  Scenario: An admin correction creates an audit entry
    Given a controllable attendance session with an enrolled student
    When the administrator marks the student present with a valid reason
    Then a correction audit entry is created
