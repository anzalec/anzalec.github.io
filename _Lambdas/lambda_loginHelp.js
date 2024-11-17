const AWS = require('aws-sdk');
const mysql = require('mysql2/promise');

// Configure the MySQL connection
const dbConfig = {
    host: 'patientdata.cbg8ucgomro2.us-east-2.rds.amazonaws.com',
    user: 'admin',
    password: 'SmartStride!',
    database: 'patient_data'
};

exports.handler = async (event) => {
    let connection;
    try {
        const { action, username, answer, userType } = JSON.parse(event.body);
        
        connection = await mysql.createConnection(dbConfig);
        
        // Determine which table to query based on userType
        const table = userType === 'doctor' ? 'doctors' : 'patients';
        
        if (action === 'getQuestion') {
            const [rows] = await connection.execute(
                `SELECT security_question FROM ${table} WHERE username = ?`,
                [username]
            );
            
            if (rows.length > 0) {
                return {
                    statusCode: 200,
                    body: JSON.stringify({ question: rows[0].security_question }),
                };
            } else {
                return {
                    statusCode: 404,
                    body: JSON.stringify({ error: 'User not found' }),
                };
            }
        } else if (action === 'recoverPassword') {
            const [rows] = await connection.execute(
                `SELECT password FROM ${table} WHERE username = ? AND security_question_answer = ?`,
                [username, answer]
            );
            
            if (rows.length > 0) {
                return {
                    statusCode: 200,
                    body: JSON.stringify({ password: rows[0].password }),
                };
            } else {
                return {
                    statusCode: 401,
                    body: JSON.stringify({ error: 'Incorrect answer' }),
                };
            }
        } else {
            return {
                statusCode: 400,
                body: JSON.stringify({ error: 'Invalid action' }),
            };
        }
    } catch (error) {
        console.error('Error:', error);
        return {
            statusCode: 500,
            body: JSON.stringify({ error: 'Internal server error' }),
        };
    } finally {
        if (connection) {
            await connection.end();
        }
    }
};
